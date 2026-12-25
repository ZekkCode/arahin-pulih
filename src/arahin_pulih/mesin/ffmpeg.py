"""Perintah ffmpeg dalam dua mode: 'cpu' dan 'gpu'.

Mode GPU di Windows (berfungsi di Vega 8, 2026-12-25):
  denoise -> nlmeans_opencl, upscale -> libplacebo (Vulkan), encode -> h264_amf.
  HASIL BENCHMARK di Vega 8: mode GPU LEBIH LAMBAT dari CPU (denoise 3.09 vs 3.89 fps;
  upscale+encode 3.9 vs 8.1 fps). Jadi di laptop pemilik ffmpeg tetap CPU; GPU dipakai untuk model warna.
Mode GPU di Linux/NVIDIA (Kaggle): encode -> h264_nvenc (denoise & scale tetap CPU kecuali terbukti tersedia).
Deflicker, hqdn3d, cas, drawtext selalu CPU (tidak ada versi GPU-nya / sudah ringan).
"""
import json
import shutil
import subprocess
import sys
from fractions import Fraction

from .. import jalur

KEKUATAN_NLMEANS = {"ringan": 2.5, "sedang": 3.5, "kuat": 5.0}


def perlu_ffmpeg():
    for t in ("ffmpeg", "ffprobe"):
        if shutil.which(t) is None:
            raise RuntimeError(f"'{t}' tidak ditemukan. Windows: winget install Gyan.FFmpeg")


def probe(path) -> dict:
    out = subprocess.check_output(["ffprobe", "-v", "error", "-print_format", "json",
                                   "-show_streams", "-show_format", str(path)])
    info = json.loads(out)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    fps = Fraction(v.get("avg_frame_rate") or v["r_frame_rate"])
    if fps == 0:
        fps = Fraction(v["r_frame_rate"])
    dur = float(info["format"].get("duration") or v.get("duration") or 0)
    n = int(v["nb_frames"]) if str(v.get("nb_frames", "")).isdigit() else int(round(dur * fps))
    return {
        "lebar": int(v["width"]), "tinggi": int(v["height"]),
        "fps": fps, "fps_teks": f"{fps.numerator}/{fps.denominator}",
        "durasi": dur, "frame": n,
        "ada_audio": any(s["codec_type"] == "audio" for s in info["streams"]),
    }


def pilih_mode(minta: str = "auto") -> str:
    if minta in ("cpu", "gpu"):
        return minta
    if jalur.BENCHMARK_LOKAL.exists():
        try:
            b = json.loads(jalur.BENCHMARK_LOKAL.read_text(encoding="utf-8"))
            m = b.get("rekomendasi", {}).get("ffmpeg")
            if m in ("cpu", "gpu"):
                return m
        except Exception:
            pass
    return "cpu"


def _di_windows() -> bool:
    return sys.platform == "win32"


# ----------------------------------------------------------------------------- denoise (pembaca)
def perintah_baca(src, mulai_detik: float, jumlah_frame: int, denoise: dict, mode: str, thread: int) -> list:
    """ffmpeg yang membaca satu segmen, membersihkan noise, dan mengeluarkan frame abu-abu mentah ke stdout."""
    kekuatan = denoise.get("kekuatan", "sedang")
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-threads", str(thread)]
    gpu = mode == "gpu" and _di_windows() and kekuatan != "mati"
    if gpu:
        cmd += ["-init_hw_device", "opencl=gpu", "-filter_hw_device", "gpu"]
    cmd += ["-ss", f"{mulai_detik:.6f}", "-i", str(src), "-frames:v", str(jumlah_frame), "-an"]

    f = ["format=gray"]
    if denoise.get("deflicker", True):
        f.append("deflicker=mode=pm:size=7")
    if kekuatan == "mati":
        pass
    elif kekuatan == "cepat":
        f.append("hqdn3d=3:0:6:0")
    elif gpu:
        s = KEKUATAN_NLMEANS.get(kekuatan, 3.5)
        f += ["format=yuv420p", "hwupload", f"nlmeans_opencl=s={s}:p=5:r=11", "hwdownload",
              "format=yuv420p", "hqdn3d=0:0:4:0", "format=gray"]
    else:
        s = KEKUATAN_NLMEANS.get(kekuatan, 3.5)
        f += [f"nlmeans=s={s}:p=5:r=11", "hqdn3d=0:0:4:0"]
    cmd += ["-filter_threads", str(thread), "-vf", ",".join(f),
            "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    return cmd


# ----------------------------------------------------------------------------- upscale + encode (penulis)
def ukuran_keluaran(w: int, h: int, sisi_pendek: int) -> tuple[int, int]:
    s = sisi_pendek or min(w, h)
    if w <= h:
        ow = s // 2 * 2
        oh = int(round(h * ow / w / 2)) * 2
    else:
        oh = s // 2 * 2
        ow = int(round(w * oh / h / 2)) * 2
    return ow, oh


def perintah_tulis(dst, w, h, fps_teks, skala: dict, encode: dict, filter_judul: list,
                   mode: str, thread: int, encoder_tersedia: set) -> list:
    """ffmpeg yang menerima frame BGR mentah dari stdin, upscale, sharpen, judul, lalu encode satu segmen."""
    ow, oh = ukuran_keluaran(w, h, int(skala.get("sisi_pendek", 1080)))
    gpu_win = mode == "gpu" and _di_windows()
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-y", "-threads", str(thread)]
    if gpu_win and (ow, oh) != (w, h):
        cmd += ["-init_hw_device", "vulkan=vk", "-filter_hw_device", "vk"]
    cmd += ["-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", fps_teks, "-i", "-"]

    f = []
    if (ow, oh) != (w, h):
        if gpu_win:
            # scale_vulkan hanya bilinear -> pakai libplacebo (ewa_lanczos) supaya kualitas setara Lanczos CPU
            f += ["format=yuv420p", "hwupload", f"libplacebo=w={ow}:h={oh}:upscaler=ewa_lanczos:format=yuv420p",
                  "hwdownload", "format=yuv420p"]
        else:
            f.append(f"scale={ow}:{oh}:flags=lanczos")
    if float(skala.get("sharpen", 0)) > 0:
        f.append(f"cas={skala['sharpen']}")
    if int(skala.get("grain", 0)) > 0:
        f.append(f"noise=c0s={int(skala['grain'])}:c0f=t")
    f += filter_judul
    f.append("format=yuv420p")
    cmd += ["-filter_threads", str(thread), "-vf", ",".join(f)]

    crf = int(encode.get("crf", 16))
    if mode == "gpu" and _di_windows() and "h264_amf" in encoder_tersedia:
        cmd += ["-c:v", "h264_amf", "-quality", "quality", "-rc", "cqp",
                "-qp_i", str(crf), "-qp_p", str(crf + 2), "-qp_b", str(crf + 4)]
    elif mode == "gpu" and not _di_windows() and "h264_nvenc" in encoder_tersedia:
        cmd += ["-c:v", "h264_nvenc", "-preset", "p6", "-rc", "vbr", "-cq", str(crf + 3), "-b:v", "0"]
    else:
        cmd += ["-c:v", "libx264", "-preset", encode.get("preset", "medium"), "-crf", str(crf)]
    cmd += ["-pix_fmt", "yuv420p", "-video_track_timescale", "90000", str(dst)]
    return cmd


def encoder_tersedia() -> set:
    try:
        out = subprocess.check_output(["ffmpeg", "-hide_banner", "-encoders"], text=True, stderr=subprocess.DEVNULL)
    except Exception:
        return set()
    return {e for e in ("libx264", "h264_amf", "h264_nvenc") if f" {e} " in out}


def gabung(segmen: list, src, dst, ada_audio: bool, folder_kerja):
    """Sambung segmen video (tanpa encode ulang) + audio asli."""
    daftar = folder_kerja / "daftar-segmen.txt"
    daftar.write_text("".join(f"file '{p.name}'\n" for p in segmen), encoding="utf-8")
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "concat", "-safe", "0", "-i", daftar.name]
    if ada_audio:
        cmd += ["-i", str(src), "-map", "0:v", "-map", "1:a", "-c:a", "copy", "-shortest"]
    cmd += ["-c:v", "copy", "-movflags", "+faststart", str(dst)]
    subprocess.check_call(cmd, cwd=str(folder_kerja))
