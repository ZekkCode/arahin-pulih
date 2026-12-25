#!/usr/bin/env python3
"""
restore_video.py - Restorasi video hitam-putih lama secara LOKAL (tanpa langganan / cloud).

Tahapan:
  1. Denoise + deflicker   (ffmpeg: nlmeans + hqdn3d + deflicker)
  2. Pewarnaan AI          (DDColor ONNX, jalan di CPU lewat onnxruntime)
     - warna dihitung di resolusi kecil lalu ditempel ke detail asli (luma tetap tajam)
     - smoothing antar-frame supaya warna tidak berkedip, reset otomatis di pergantian adegan
     - teks/caption putih dijaga tetap putih
  3. Upscale + sharpen     (Lanczos ke 1080p + Contrast Adaptive Sharpening)
  4. Encode H.264 + audio asli disalin apa adanya

File asli TIDAK pernah diubah. Hasil: "<nama> - restored.mp4" di folder yang sama.
Proses bisa dilanjutkan: kalau hasil denoise sudah ada di folder kerja, tahap 1 dilewati.

Pemakaian cepat:
  python restore_video.py "video.mp4"
  python restore_video.py "video.mp4" --denoise strong --saturation 1.15 --height 1440
  python restore_video.py --setup            # install onnxruntime + download model (sekali saja)

Ketik  python restore_video.py -h  untuk semua opsi.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import zlib
from pathlib import Path

MODEL_DIR = Path.home() / ".video-restore" / "models"
MODEL_URL = "https://github.com/facefusion/facefusion-assets/releases/download/models-3.0.0/ddcolor.onnx"
MODEL_HASH_URL = "https://github.com/facefusion/facefusion-assets/releases/download/models-3.0.0/ddcolor.hash"
MODEL_PATH = MODEL_DIR / "ddcolor.onnx"

DENOISE_PRESETS = {
    # nama: filter ffmpeg (input sudah grayscale)
    "off": "null",
    "light": "hqdn3d=2:0:4:0",
    "medium": "nlmeans=s=3.5:p=5:r=11,hqdn3d=0:0:4:4",
    "strong": "nlmeans=s=5:p=7:r=13,hqdn3d=1:0:6:6",
}


# ----------------------------------------------------------------------------- utils
def log(msg):
    print(f"[restore] {msg}", flush=True)


def need(tool):
    if shutil.which(tool) is None:
        sys.exit(f"'{tool}' tidak ditemukan. Install dulu: winget install Gyan.FFmpeg")


def probe(path):
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_streams", "-show_format", str(path)])
    info = json.loads(out)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    has_audio = any(s["codec_type"] == "audio" for s in info["streams"])
    num, den = v["r_frame_rate"].split("/")
    fps = float(num) / float(den)
    dur = float(info["format"].get("duration", 0))
    return int(v["width"]), int(v["height"]), v["r_frame_rate"], fps, dur, has_audio


def fmt_time(sec):
    sec = int(max(sec, 0))
    return f"{sec // 3600:d}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


# ----------------------------------------------------------------------------- setup
def setup():
    """Install onnxruntime + download model DDColor (sekali saja)."""
    log("Install paket Python: numpy, opencv-python, onnxruntime (dari PyPI)")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q",
                           "numpy", "opencv-python", "onnxruntime"])
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    if MODEL_PATH.exists() and MODEL_PATH.stat().st_size > 900_000_000:
        log(f"Model sudah ada: {MODEL_PATH}")
    else:
        log(f"Download model DDColor (~980 MB) dari GitHub facefusion-assets ke {MODEL_PATH}")
        import urllib.request
        tmp = MODEL_PATH.with_suffix(".part")

        def hook(blocks, bs, total):
            if total > 0:
                pct = min(100, blocks * bs * 100 // total)
                print(f"\r  {pct:3d}%", end="", flush=True)
        urllib.request.urlretrieve(MODEL_URL, tmp, hook)
        print()
        tmp.replace(MODEL_PATH)
    verify_model()
    log("Setup selesai.")


def verify_model():
    try:
        import urllib.request
        expected = urllib.request.urlopen(MODEL_HASH_URL, timeout=20).read().decode().strip()
    except Exception:
        log("  (hash online tidak bisa dicek, lewati verifikasi)")
        return
    crc = 0
    with open(MODEL_PATH, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 24), b""):
            crc = zlib.crc32(chunk, crc)
    got = format(crc, "08x")
    if got != expected:
        sys.exit(f"Checksum model TIDAK cocok ({got} != {expected}). Hapus {MODEL_PATH} lalu jalankan --setup lagi.")
    log(f"  checksum model OK ({got})")


# ----------------------------------------------------------------------------- stage 1
def denoise(src, dst, preset, deflicker):
    chain = ["format=gray"]
    if deflicker:
        chain.append("deflicker=mode=pm:size=7")
    chain.append(DENOISE_PRESETS[preset])
    chain.append("format=yuv420p")
    log(f"Tahap 1/3: denoise ({preset}) + deflicker={'on' if deflicker else 'off'} -> {dst.name}")
    tmp = dst.with_name(dst.stem + ".part.mp4")
    subprocess.check_call([
        "ffmpeg", "-v", "error", "-stats", "-y", "-i", str(src), "-an",
        "-vf", ",".join(chain), "-c:v", "libx264", "-crf", "12", "-preset", "fast", str(tmp)])
    tmp.replace(dst)


# ----------------------------------------------------------------------------- stage 2+3
class Colorizer:
    def __init__(self, model_path, size, threads):
        import numpy as np
        import onnxruntime as ort
        self.np = np
        so = ort.SessionOptions()
        so.intra_op_num_threads = threads
        so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        self.sess = ort.InferenceSession(str(model_path), so, providers=["CPUExecutionProvider"])
        self.inp = self.sess.get_inputs()[0].name
        shape = self.sess.get_inputs()[0].shape
        # model punya ukuran tetap? pakai itu. Kalau dinamis pakai --color-size
        if isinstance(shape[2], int) and isinstance(shape[3], int):
            self.size = (shape[3], shape[2])
        else:
            self.size = (size, size)

    def ab(self, gray_u8):
        """gray uint8 HxW -> ab float32 (h, w, 2) di resolusi model (LAB OpenCV float)."""
        import cv2
        np = self.np
        small = cv2.resize(gray_u8, self.size, interpolation=cv2.INTER_AREA)
        rgb = np.repeat(small[:, :, None], 3, axis=2).astype(np.float32) / 255.0
        L = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)[:, :, :1]
        lab = np.concatenate([L, np.zeros_like(L), np.zeros_like(L)], axis=-1)
        rgb = cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)
        x = rgb.transpose(2, 0, 1)[None].astype(np.float32)
        out = self.sess.run(None, {self.inp: x})[0][0]  # (2, h, w)
        return out.transpose(1, 2, 0).astype(np.float32)


def detect_region(path, w, h):
    """Cari area film (tanpa bar hitam & caption di bar) dari proyeksi maksimum 24 frame."""
    import cv2
    import numpy as np
    cap = cv2.VideoCapture(str(path))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
    acc = None
    for k in range(24):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(n * (k + 0.5) / 24))
        ok, f = cap.read()
        if not ok:
            continue
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        acc = g if acc is None else np.maximum(acc, g)
    cap.release()
    if acc is None:
        return 0, 0, w, h

    def longest_run(mask):
        best, start, cur = (0, 0), None, 0
        for idx, v in enumerate(list(mask) + [False]):
            if v and start is None:
                start = idx
            elif not v and start is not None:
                if idx - start > best[1] - best[0]:
                    best = (start, idx)
                start = None
        return best

    # bar hitam = piksel yang gelap di SEMUA frame sampel. Caption di bar biasanya di tengah,
    # sedangkan film mengisi sampai pinggir -> baris film = ada isi di tepi kiri ATAU kanan.
    lit = acc > 20
    edge = max(4, w // 8)
    left, right = lit[:, :edge].mean(1), lit[:, -edge:].mean(1)
    middle = lit.mean(1)
    rows = ((left > 0.3) | (right > 0.3)) & (middle > 0.3)
    y0, y1 = longest_run(rows)
    if y1 - y0 < h * 0.2:
        return 0, 0, w, h
    x0, x1 = longest_run(lit[y0:y1].mean(0) > 0.1)
    if x1 - x0 < w * 0.2:
        x0, x1 = 0, w
    # rapikan ke angka genap; kalau hampir penuh, pakai full frame
    x0, y0 = x0 // 2 * 2, y0 // 2 * 2
    rw, rh = (x1 - x0) // 2 * 2, (y1 - y0) // 2 * 2
    if rw >= w * 0.97 and rh >= h * 0.97:
        return 0, 0, w, h
    return x0, y0, rw, rh


def title_filters(args, work, W, H, film_bottom):
    """Filter drawtext untuk judul + credit. File font/teks disalin ke folder kerja."""
    if not args.title and not args.credit:
        return []
    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    # posisi: kalau ada bar hitam di bawah film, taruh di tengah bar itu; kalau tidak, dekat bawah
    if args.title_y is not None:
        cy = args.title_y
    elif film_bottom < 0.82:
        cy = film_bottom + (1 - film_bottom) * 0.38
    else:
        cy = 0.86
    t_size = int(W * args.title_scale)
    c_size = int(t_size * 0.55)
    fade = "alpha='if(lt(t,0.3),0,if(lt(t,1.3),(t-0.3),1))'"
    out = []
    y_title = int(H * cy - (t_size + c_size * 1.4) / 2)
    for kind, text, font, size, color, y in (
            ("title", args.title, args.title_font, t_size, args.title_color, y_title),
            ("credit", args.credit, args.credit_font, c_size, args.credit_color, int(y_title + t_size * 1.35))):
        if not text:
            continue
        fsrc = Path(font) if Path(font).is_absolute() else fonts / font
        if not fsrc.exists():
            sys.exit(f"Font tidak ditemukan: {fsrc}")
        shutil.copyfile(fsrc, work / f"{kind}.ttf")
        (work / f"{kind}.txt").write_text(text, encoding="utf-8")
        sh = max(2, size // 18)
        out.append(
            f"drawtext=fontfile={kind}.ttf:textfile={kind}.txt:fontsize={size}:fontcolor={color}:"
            f"x=(w-text_w)/2:y={y}:shadowcolor=black@0.85:shadowx={sh}:shadowy={sh}:{fade}")
    return out


def colorize_and_encode(args, src, denoised, out_path, w, h, rate, fps, n_frames, has_audio, work, region):
    import cv2
    import numpy as np

    threads = args.threads or os.cpu_count() or 4
    cv2.setNumThreads(threads)
    col = None
    if not args.no_color:
        if not MODEL_PATH.exists():
            sys.exit(f"Model tidak ada di {MODEL_PATH}. Jalankan dulu: python {Path(__file__).name} --setup")
        col = Colorizer(MODEL_PATH, args.color_size, threads)
        log(f"Tahap 2/3: pewarnaan DDColor @ {col.size[0]}x{col.size[1]}, tiap {args.color_every} frame, "
            f"smoothing {args.smooth}")
    else:
        log("Tahap 2/3: pewarnaan dilewati (--no-color)")

    # area yang diwarnai (film saja, tanpa bar hitam / caption di luar film)
    rx, ry, rw, rh = region
    if (rw, rh) != (w, h):
        log(f"  area film yang diwarnai: {rw}x{rh} di posisi ({rx},{ry}); di luar area tetap hitam-putih")

    # resolusi akhir: sisi pendek = --size (video vertikal 1080x1920, landscape 1920x1080 / 1452x1080)
    short = args.size if args.size else min(w, h)
    if w <= h:
        out_w = short // 2 * 2
        out_h = int(round(h * out_w / w / 2)) * 2
    else:
        out_h = short // 2 * 2
        out_w = int(round(w * out_h / h / 2)) * 2
    vf = []
    if (out_w, out_h) != (w, h):
        vf.append(f"scale={out_w}:{out_h}:flags=lanczos")
    if args.sharpen > 0:
        vf.append(f"cas={args.sharpen}")
    if args.grain > 0:
        vf.append(f"noise=c0s={args.grain}:c0f=t")
    vf += title_filters(args, work, out_w, out_h, (ry + rh) / h)
    vf.append("format=yuv420p")
    log(f"Tahap 3/3: upscale {w}x{h} -> {out_w}x{out_h}, sharpen {args.sharpen}, encode x264 CRF {args.crf}")

    reader = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", str(denoised), "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        stdout=subprocess.PIPE, bufsize=w * h * 4)
    enc_cmd = ["ffmpeg", "-v", "error", "-y",
               "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", rate, "-i", "-"]
    if has_audio:
        enc_cmd += ["-i", str(src), "-map", "0:v", "-map", "1:a", "-c:a", "copy"]
    enc_cmd += ["-vf", ",".join(vf), "-c:v", "libx264", "-preset", args.preset, "-crf", str(args.crf),
                "-movflags", "+faststart", "-shortest", str(out_path)]
    # cwd = folder kerja: file font & teks judul dirujuk dengan nama pendek (tanpa masalah escape path)
    writer = subprocess.Popen(enc_cmd, stdin=subprocess.PIPE, cwd=str(work))

    frame_bytes = w * h
    prev_small = None
    ab_state = None      # ab untuk frame sekarang (resolusi model)
    key_ab = None        # ab keyframe terakhir (sudah di-smooth)
    key_m = None         # gray keyframe terakhir (resolusi model)
    if col is not None:
        gx, gy = np.meshgrid(np.arange(col.size[0], dtype=np.float32),
                             np.arange(col.size[1], dtype=np.float32))

    def warp(ab_src, cur_m, src_m):
        """Geser warna dari frame src ke frame cur pakai optical flow (cur -> src)."""
        flow = cv2.calcOpticalFlowFarneback(cur_m, src_m, None, 0.5, 3, 21, 3, 5, 1.1, 0)
        return cv2.remap(ab_src, gx + flow[..., 0], gy + flow[..., 1],
                         interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    i = 0
    since_key = 10 ** 9
    t0 = time.time()
    last_print = 0
    alpha = 1.0 - args.smooth  # bobot frame baru

    try:
        while True:
            buf = reader.stdout.read(frame_bytes)
            if len(buf) < frame_bytes:
                break
            gray = np.frombuffer(buf, np.uint8).reshape(h, w)

            if col is None:
                bgr = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
            else:
                full = gray
                gray = full[ry:ry + rh, rx:rx + rw]   # hanya area film
                # --- deteksi pergantian adegan (beda rata-rata piksel di thumbnail)
                small = cv2.resize(gray, (64, 48), interpolation=cv2.INTER_AREA).astype(np.float32)
                cut = prev_small is None or float(np.mean(np.abs(small - prev_small))) > args.cut_threshold
                prev_small = small

                # frame kecil seukuran model, untuk optical flow
                cur_m = cv2.resize(gray, col.size, interpolation=cv2.INTER_AREA)

                if cut or since_key >= args.color_every:
                    # keyframe: AI menghitung warna baru
                    ab_new = col.ab(gray)
                    if cut or key_ab is None:
                        key_ab = ab_new
                    else:
                        # blend dengan warna lama yang sudah digeser mengikuti gerakan -> tidak berkedip
                        prev = warp(key_ab, cur_m, key_m)
                        key_ab = alpha * ab_new + (1 - alpha) * prev
                    key_m = cur_m
                    ab_state = key_ab
                    since_key = 0
                else:
                    # frame di antara keyframe: geser warna keyframe mengikuti gerakan (optical flow)
                    ab_state = warp(key_ab, cur_m, key_m)
                since_key += 1

                # --- gabungkan: L dari frame asli (tajam), ab dari model (di-upscale halus)
                f = gray.astype(np.float32) / 255.0
                L = cv2.cvtColor(np.repeat(f[:, :, None], 3, axis=2), cv2.COLOR_RGB2LAB)[:, :, 0]
                ab = cv2.resize(ab_state, (rw, rh), interpolation=cv2.INTER_CUBIC) * args.saturation
                if args.max_chroma > 0:
                    # batasi warna yang terlalu neon secara halus (tanh soft-clip)
                    mag = np.sqrt(ab[..., 0] ** 2 + ab[..., 1] ** 2) + 1e-6
                    ab *= (args.max_chroma * np.tanh(mag / args.max_chroma) / mag)[:, :, None]
                if args.protect_white:
                    # teks putih / langit terlalu terang -> kurangi warna supaya tidak ikut ter-tint
                    k = np.clip((L - 88.0) / 8.0, 0.0, 1.0)[:, :, None]
                    ab *= (1.0 - 0.85 * k)
                lab = np.dstack([L, ab]).astype(np.float32)
                bgr = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
                bgr = np.clip(bgr * 255.0 + 0.5, 0, 255).astype(np.uint8)
                if (rw, rh) != (w, h):
                    canvas = cv2.cvtColor(full, cv2.COLOR_GRAY2BGR)
                    canvas[ry:ry + rh, rx:rx + rw] = bgr
                    bgr = canvas

            writer.stdin.write(bgr.tobytes())
            i += 1
            now = time.time()
            if now - last_print > 5 or i == n_frames:
                last_print = now
                speed = i / (now - t0)
                eta = (n_frames - i) / speed if speed > 0 and n_frames else 0
                print(f"\r  frame {i}/{n_frames}  {speed:.2f} fps  ETA {fmt_time(eta)}   ", end="", flush=True)
    finally:
        print()
        try:
            writer.stdin.close()
        except Exception:
            pass
        writer.wait()
        reader.kill()
    if writer.returncode != 0:
        sys.exit("Encode gagal (lihat pesan ffmpeg di atas).")
    log(f"Selesai dalam {fmt_time(time.time() - t0)} -> {out_path}")


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="Restorasi + pewarnaan video hitam-putih lama, lokal di CPU.")
    ap.add_argument("input", nargs="?", help="file video sumber")
    ap.add_argument("-o", "--output", help="file hasil (default: '<nama> - restored.mp4')")
    ap.add_argument("--setup", action="store_true", help="install onnxruntime + download model DDColor")
    ap.add_argument("--denoise", choices=list(DENOISE_PRESETS), default="medium", help="kekuatan denoise")
    ap.add_argument("--no-deflicker", action="store_true", help="matikan deflicker kecerahan")
    ap.add_argument("--no-color", action="store_true", help="jangan warnai (hanya restorasi)")
    ap.add_argument("--color-size", type=int, default=256, help="resolusi kerja model warna (256 cepat, 384/512 lebih detail tapi lambat)")
    ap.add_argument("--color-every", type=int, default=8, help="AI hitung warna tiap N frame, sisanya dirambatkan via optical flow (1 = tiap frame, paling akurat tapi sangat lambat)")
    ap.add_argument("--smooth", type=float, default=0.5, help="0..0.9 smoothing warna antar-frame (lebih besar = lebih stabil)")
    ap.add_argument("--saturation", type=float, default=1.0, help="pengali saturasi warna")
    ap.add_argument("--max-chroma", type=float, default=45.0, help="batas lembut kepekatan warna supaya tidak neon (0 = tanpa batas)")
    ap.add_argument("--no-protect-white", dest="protect_white", action="store_false", help="jangan jaga teks putih tetap putih")
    ap.add_argument("--cut-threshold", type=float, default=22.0, help="sensitivitas deteksi pergantian adegan")
    ap.add_argument("--color-region", default="auto",
                    help="area yang diwarnai: auto (deteksi film, abaikan bar hitam), full, atau x,y,w,h")
    ap.add_argument("--size", "--height", dest="size", type=int, default=1080,
                    help="sisi pendek output: 1080 = HD (vertikal jadi 1080x1920). 0 = resolusi asli")
    ap.add_argument("--title", help="teks judul, mis. \"Indonesia Masa Lampau\"")
    ap.add_argument("--credit", help="teks kecil di bawah judul, mis. \"fb @IndonesiaPASt\"")
    ap.add_argument("--title-y", type=float, help="posisi vertikal judul 0..1 (default otomatis: di bar hitam bawah film)")
    ap.add_argument("--title-scale", type=float, default=0.07, help="ukuran judul relatif lebar video")
    ap.add_argument("--title-font", default="georgiab.ttf", help="font judul (nama file di C:\\Windows\\Fonts atau path lengkap)")
    ap.add_argument("--credit-font", default="segoeuib.ttf", help="font credit")
    ap.add_argument("--title-color", default="0xF3E6C8", help="warna judul (hex 0xRRGGBB atau nama warna)")
    ap.add_argument("--credit-color", default="0xD6B46A", help="warna credit")
    ap.add_argument("--sharpen", type=float, default=0.35, help="0..1 kekuatan sharpen setelah upscale")
    ap.add_argument("--grain", type=int, default=0, help="tambah film grain halus (mis. 4) supaya tidak terlihat plastik")
    ap.add_argument("--crf", type=int, default=16, help="kualitas x264 (lebih kecil = lebih bagus/besar)")
    ap.add_argument("--preset", default="medium", help="preset x264")
    ap.add_argument("--threads", type=int, default=0, help="jumlah thread CPU (0 = semua)")
    ap.add_argument("--workdir", help="folder file sementara (default: <folder video>/work/<nama>)")
    ap.add_argument("--start", type=float, help="(tes) mulai detik ke-")
    ap.add_argument("--duration", type=float, help="(tes) hanya proses N detik")
    args = ap.parse_args()

    if args.setup:
        setup()
        if not args.input:
            return
    if not args.input:
        ap.print_help()
        return

    need("ffmpeg")
    need("ffprobe")
    src = Path(args.input).resolve()
    if not src.exists():
        sys.exit(f"File tidak ada: {src}")

    test = args.start is not None or args.duration is not None
    stem = src.stem
    work = Path(args.workdir) if args.workdir else src.parent / "work" / stem
    work.mkdir(parents=True, exist_ok=True)

    # untuk tes: potong klip dulu supaya cepat
    if test:
        ss = args.start or 0
        clip = work / f"clip_{ss:g}_{args.duration or 0:g}.mp4"
        cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-i", str(src)]
        if args.duration:
            cmd += ["-t", str(args.duration)]
        cmd += ["-c:v", "libx264", "-crf", "10", "-preset", "fast", "-c:a", "aac", "-b:a", "192k", str(clip)]
        subprocess.check_call(cmd)
        src_used = clip
        tag = f"test {ss:g}s"
    else:
        src_used = src
        tag = None

    w, h, rate, fps, dur, has_audio = probe(src_used)
    n_frames = int(round(dur * fps))
    log(f"Sumber: {src_used.name}  {w}x{h} @ {fps:.3f} fps, {fmt_time(dur)}, ~{n_frames} frame")

    dn_name = f"01_denoised_{args.denoise}{'_nodfl' if args.no_deflicker else ''}{'_' + clip.stem if test else ''}.mp4"
    denoised = work / dn_name
    if denoised.exists():
        log(f"Tahap 1/3: pakai hasil denoise yang sudah ada ({denoised.name})")
    else:
        denoise(src_used, denoised, args.denoise, not args.no_deflicker)

    if args.output:
        out = Path(args.output).resolve()
    else:
        suffix = " - restored" + (" (warna)" if not args.no_color else "") + (f" [{tag}]" if tag else "")
        out = src.parent / f"{stem}{suffix}.mp4"
    if out.resolve() == src:
        sys.exit("Output tidak boleh sama dengan file asli.")

    if args.color_region == "full":
        region = (0, 0, w, h)
    elif args.color_region == "auto":
        region = detect_region(denoised, w, h)
    else:
        region = tuple(int(v) for v in args.color_region.split(","))

    colorize_and_encode(args, src_used, denoised, out, w, h, rate, fps, n_frames, has_audio, work, region)


if __name__ == "__main__":
    main()
