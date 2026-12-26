"""Server lokal GUI Arahin Pulih (hanya 127.0.0.1, tanpa dependensi tambahan).

Keamanan (SECURITY.md):
- bind ke 127.0.0.1 saja; header Host wajib 127.0.0.1/localhost:<port> (mencegah DNS rebinding)
- setiap aksi (POST/PUT) wajib header X-RS-Token = token acak per sesi yang disisipkan ke halaman
  (situs lain di browser tidak bisa memerintah Arahin Pulih)
- path file yang boleh dibuka/dibaca dibatasi ke folder proyek & media
- nilai rahasia tidak pernah dikirim ke browser (hanya ada/tidak)

GUI tidak menjalankan pekerjaan di dalam prosesnya sendiri: setiap pekerjaan adalah proses
'python -m arahin_pulih jalankan ...' terpisah. GUI membaca status.json & log. Jadi menutup GUI
tidak menghentikan render, dan render yang terhenti bisa dilanjutkan dari GUI maupun terminal.
"""
import json
import mimetypes
import os
import re
import secrets
import subprocess
import sys
import threading
import time
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

import psutil

from .. import __version__, jalur, konfigurasi, model
from ..mesin import ffmpeg as ff
from ..penjaga import sensor

PUBLIC = jalur.PUBLIC
EKSTENSI_VIDEO = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v", ".mpg", ".mpeg", ".wmv"}
PENGATURAN_BOLEH = {  # kunci batas-aman.yaml yang boleh diubah dari GUI -> (tipe, min, max)
    "suhu_jeda_c": (int, 60, 100), "suhu_lanjut_c": (int, 50, 95), "maks_thread": (int, 1, 64),
    "hanya_saat_dicas": (bool, None, None), "prioritas": (str, None, None),
    "interval_cek_detik": (int, 3, 120), "ambang_throttle_persen": (int, 30, 100),
    "throttle_berturut": (int, 1, 20), "istirahat_throttle_menit": (int, 1, 60),
    "istirahat_tiap_menit": (int, 0, 600), "istirahat_lama_menit": (int, 1, 60),
    "onnx_mesin": (str, None, None), "ffmpeg_mode": (str, None, None),
}
PILIHAN_STR = {"prioritas": {"normal", "rendah", "sangat_rendah"},
               "onnx_mesin": {"auto", "cpu", "directml", "cuda"}, "ffmpeg_mode": {"auto", "cpu", "gpu"}}


# ---------------------------------------------------------------------------- sensor latar
class SensorLatar:
    """typeperf butuh 1-2 detik; dibaca di thread latar supaya API tetap cepat."""
    def __init__(self):
        self.data = {}
        threading.Thread(target=self._loop, daemon=True, name="gui-sensor").start()

    def _loop(self):
        while True:
            try:
                self.data = sensor.ringkasan() | {"waktu": datetime.now().isoformat(timespec="seconds")}
            except Exception as e:
                self.data = {"galat": str(e)}
            time.sleep(8)


# ---------------------------------------------------------------------------- pekerjaan
def _baca_json(p: Path) -> dict | None:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def _hidup(pid) -> bool:
    try:
        pr = psutil.Process(int(pid))
        return pr.is_running() and "arahin_pulih" in " ".join(pr.cmdline())
    except Exception:
        return False


def daftar_pekerjaan() -> list[dict]:
    out = []
    if not jalur.KERJA.exists():
        return out
    for st in jalur.KERJA.glob("*/status.json"):
        s = _baca_json(st)
        if not s:
            continue
        folder = st.parent
        hidup = _hidup(s.get("pid")) if s.get("pid") else False
        keadaan = s.get("keadaan", "?")
        if keadaan == "berjalan" and not hidup:
            keadaan = "terhenti"
        out.append({
            "id": s.get("id"), "folder": folder.name, "sumber": s.get("sumber"),
            "nama": s.get("nama_sumber") or Path(s.get("sumber", "?")).name, "preset": s.get("preset"),
            "branding": s.get("branding"), "keadaan": keadaan, "hidup": hidup,
            "dijeda_manual": (folder / "jeda.flag").exists(), "jeda": s.get("jeda") if hidup else None,
            "segmen_selesai": len(s.get("segmen_selesai", [])), "jumlah_segmen": s.get("jumlah_segmen"),
            "progres": s.get("progres"), "keluaran": s.get("keluaran"), "dibuat": s.get("dibuat"),
            "bisa_dilanjut": bool(s.get("perintah")) and not hidup and keadaan != "selesai",
            "jenis": "lokal",
            "tes": "--durasi" in (s.get("perintah") or []) or bool(re.search(r"\[tes|_tes", str(s.get("keluaran") or ""))),
        })
    for st in jalur.KERJA.glob("kaggle-*/status-kaggle.json"):
        s = _baca_json(st)
        if s:
            out.append({"id": s["id"], "folder": st.parent.name, "sumber": s["sumber"],
                        "nama": Path(s["sumber"]).name, "preset": s.get("preset"), "keadaan": s["keadaan"],
                        "jenis": "kaggle", "dibuat": s.get("dibuat"), "keluaran": s.get("hasil"),
                        "hidup": False, "bisa_dilanjut": False})
    out.sort(key=lambda d: (not d["hidup"], d.get("dibuat") or ""), reverse=False)
    hidup = [d for d in out if d["hidup"]]
    lain = sorted([d for d in out if not d["hidup"]], key=lambda d: d.get("dibuat") or "", reverse=True)
    return hidup + lain


def folder_pekerjaan(fid: str) -> Path:
    if not re.fullmatch(r"[^/\\]+", fid or "") or fid in (".", ".."):
        raise ValueError("id pekerjaan tidak valid")
    f = (jalur.KERJA / fid).resolve()
    if f.parent != jalur.KERJA.resolve() or not f.is_dir():
        raise FileNotFoundError(fid)
    return f


def detail_pekerjaan(fid: str) -> dict:
    f = folder_pekerjaan(fid)
    s = _baca_json(f / "status.json") or {}
    ringkas = next((d for d in daftar_pekerjaan() if d["folder"] == fid), {})
    log = ""
    sumber_log = f / "log.txt"
    if (f / "log-sumber.txt").exists():
        kandidat = Path((f / "log-sumber.txt").read_text(encoding="utf-8").strip())
        if kandidat.exists() and _boleh_dibuka(kandidat):
            sumber_log = kandidat
    if sumber_log.exists():
        teks = sumber_log.read_bytes()[-200_000:].decode("utf-8", errors="replace").replace("\r", "\n")
        baris = [b for b in teks.splitlines() if b.strip() and not re.match(r"^\s+[\d.]+%\s+frame", b)]
        log = "\n".join(baris[-40:])
    return ringkas | {"status": {k: s.get(k) for k in ("wilayah", "ukuran_keluaran", "riwayat", "segmen_selesai",
                                                      "total_frame", "fps", "lebar", "tinggi", "keadaan")},
                      "log": log}


def _gambar_thumbnail(sumber: Path, detik: float, dst: Path, sepia: bool, lebar: int = 240):
    vf = f"scale={lebar}:-2"
    if sepia:
        vf = "format=gray," + vf + ",colorchannelmixer=.393:.769:.189:0:.349:.686:.168:0:.272:.534:.131"
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-ss", f"{detik:.3f}", "-i", str(sumber),
                    "-frames:v", "1", "-vf", vf, "-q:v", "4", str(dst)],
                   capture_output=True, timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def thumbnail(fid: str, k: int) -> Path | None:
    """Frame tengah segmen k: berwarna (dari hasil segmen) kalau sudah selesai, sepia (sumber) kalau belum."""
    f = folder_pekerjaan(fid)
    s = _baca_json(f / "status.json") or {}
    seg = f / f"seg_{k:05d}.mp4"
    tdir = f / "thumb"
    tdir.mkdir(exist_ok=True)
    selesai = k in s.get("segmen_selesai", []) and seg.exists()
    dst = tdir / f"{k:05d}-{'warna' if selesai else 'sumber'}.jpg"
    if not dst.exists():
        n = s.get("frame_per_segmen") or 300
        fps = s.get("fps") or 30
        if selesai:
            try:
                panjang = ff.probe(seg)["durasi"] or 1.0
            except Exception:
                panjang = 1.0
            _gambar_thumbnail(seg, panjang / 2, dst, sepia=False)
        elif s.get("sumber"):
            detik = (s.get("frame_awal", 0) + k * n + n / 2) / fps
            _gambar_thumbnail(Path(s["sumber"]), detik, dst, sepia=True)
    return dst if dst.exists() else None


def _python() -> str:
    return sys.executable


def _env_proses() -> dict:
    return dict(os.environ, PYTHONPATH=str(jalur.ROOT / "src"), PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")


def mulai_proses(argumen: list[str], log_path: Path | None = None) -> int:
    """Jalankan 'python -m arahin_pulih <argumen>' sebagai proses terpisah (tetap hidup kalau GUI ditutup)."""
    flag = 0
    if os.name == "nt":
        flag = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
    log_path = log_path or (jalur.KERJA / f"_gui-{int(time.time())}.log")
    log_path.parent.mkdir(parents=True, exist_ok=True)
    fh = open(log_path, "ab")
    p = subprocess.Popen([_python(), "-m", "arahin_pulih", *argumen], cwd=str(jalur.ROOT), env=_env_proses(),
                         stdout=fh, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, creationflags=flag)
    return p.pid


def _tunggu_folder_baru(sebelum: set, batas=60) -> str | None:
    t = time.time()
    while time.time() - t < batas:
        sekarang = {p.parent.name for p in jalur.KERJA.glob("*/status.json")}
        baru = sekarang - sebelum
        if baru:
            return sorted(baru)[0]
        time.sleep(0.5)
    return None


def buat_pekerjaan(d: dict) -> dict:
    video = Path(str(d.get("video", ""))).expanduser()
    if not video.is_absolute():
        video = (jalur.ROOT / video)
    video = video.resolve()
    if not video.is_file() or video.suffix.lower() not in EKSTENSI_VIDEO:
        raise ValueError("File video tidak ditemukan atau bukan video.")
    preset = str(d.get("preset") or "standar")
    if preset not in konfigurasi.daftar_nama(jalur.PRESET):
        raise ValueError(f"Preset tidak dikenal: {preset}")
    arg = ["jalankan", str(video), "--preset", preset]
    if d.get("branding"):
        if d["branding"] not in konfigurasi.daftar_nama(jalur.BRANDING):
            raise ValueError("Branding tidak dikenal.")
        arg += ["--branding", d["branding"]]
    for kunci in ("judul", "credit"):
        if str(d.get(kunci) or "").strip():
            arg += [f"--{kunci}", str(d[kunci]).strip()[:120]]
    mesin = str(d.get("mesin") or "auto")
    if mesin not in ("auto", "cpu", "directml", "kaggle"):
        raise ValueError("Mesin tidak dikenal.")
    arg += ["--mesin", mesin]
    if mesin != "kaggle":
        mode = str(d.get("ffmpeg") or "auto")
        if mode not in ("auto", "cpu", "gpu"):
            raise ValueError("Mode ffmpeg tidak dikenal.")
        arg += ["--ffmpeg", mode]
        if d.get("diam"):
            arg.append("--diam")
    if d.get("potong"):
        arg.append("--potong")
    if d.get("tes"):
        arg += ["--mulai", str(float(d.get("mulai") or 0)), "--durasi", str(max(1.0, min(60.0, float(d.get("durasi") or 5))))]
    if mesin == "kaggle":
        if not d.get("setuju_kaggle"):
            raise ValueError("Pengiriman ke Kaggle butuh persetujuan.")
        arg.append("--ya")    # persetujuan diberikan pemilik lewat dialog di GUI
        jalur.KERJA.mkdir(parents=True, exist_ok=True)
        log = jalur.KERJA / f"_kaggle-kirim-{int(time.time())}.log"
        pid = mulai_proses(arg, log)
        return {"pid": pid, "log": log.name, "jenis": "kaggle"}
    elif model.siap("ddcolor") is False:
        arg.append("--ya")    # GUI sudah menampilkan sumber & ukuran model sebelum tombol ditekan
    sebelum = {p.parent.name for p in jalur.KERJA.glob("*/status.json")} if jalur.KERJA.exists() else set()
    tmp_log = jalur.KERJA / f"_mulai-{int(time.time() * 1000)}.log"
    pid = mulai_proses(arg, tmp_log)
    fid = _tunggu_folder_baru(sebelum, batas=90)
    if fid is None:
        # pekerjaan lama yang dilanjutkan (folder sudah ada) -> cari lewat pid
        for d2 in daftar_pekerjaan():
            st = _baca_json(jalur.KERJA / d2["folder"] / "status.json") or {}
            if st.get("pid") == pid:
                fid = d2["folder"]
                break
    if fid:
        _pindah_log(tmp_log, jalur.KERJA / fid / "log.txt")
    return {"pid": pid, "folder": fid}


def _pindah_log(log: Path, dst: Path):
    """Catat file log mana yang sedang dipakai proses pekerjaan (dibaca GUI lewat log-sumber.txt)."""
    (dst.parent / "log-sumber.txt").write_text(str(log.resolve()), encoding="utf-8")


def aksi_pekerjaan(fid: str, aksi: str) -> dict:
    f = folder_pekerjaan(fid)
    s = _baca_json(f / "status.json") or {}
    flag = f / "jeda.flag"
    if aksi == "jeda":
        flag.write_text(datetime.now().isoformat(timespec="seconds"), encoding="utf-8")
        return {"ok": True}
    if aksi == "teruskan":
        flag.unlink(missing_ok=True)
        return {"ok": True}
    if aksi == "hentikan":
        flag.unlink(missing_ok=True)
        if s.get("pid") and _hidup(s["pid"]):
            pr = psutil.Process(int(s["pid"]))
            for c in pr.children(recursive=True):
                c.kill()
            pr.kill()
        s["keadaan"] = "terhenti"
        (f / "status.json").write_text(json.dumps(s, indent=2, ensure_ascii=False), encoding="utf-8")
        return {"ok": True}
    if aksi == "lanjutkan":
        if s.get("pid") and _hidup(s["pid"]):
            return {"ok": True, "catatan": "sudah berjalan"}
        if not s.get("perintah"):
            raise ValueError("Perintah asli tidak tersimpan; jalankan ulang dari Video baru.")
        argumen = [a for a in s["perintah"]]
        tmp_log = f / f"log-{int(time.time())}.txt"
        pid = mulai_proses(argumen, tmp_log)
        _pindah_log(tmp_log, f / "log.txt")
        return {"ok": True, "pid": pid}
    raise ValueError("aksi tidak dikenal")


# ---------------------------------------------------------------------------- pengaturan
def baca_pengaturan() -> dict:
    return konfigurasi.batas_aman()


def simpan_pengaturan(baru: dict) -> dict:
    """Ubah nilai di batas-aman.yaml baris per baris supaya komentar tetap utuh."""
    path = jalur.PENGATURAN / "batas-aman.yaml"
    teks = path.read_text(encoding="utf-8")
    for k, v in baru.items():
        if k not in PENGATURAN_BOLEH:
            raise ValueError(f"Pengaturan '{k}' tidak boleh diubah dari GUI.")
        tipe, lo, hi = PENGATURAN_BOLEH[k]
        if tipe is bool:
            v = bool(v)
            nilai = "true" if v else "false"
        elif tipe is int:
            v = int(v)
            if not (lo <= v <= hi):
                raise ValueError(f"{k} harus {lo}-{hi}.")
            nilai = str(v)
        else:
            v = str(v)
            if v not in PILIHAN_STR.get(k, set()):
                raise ValueError(f"Nilai {k} tidak valid.")
            nilai = v
        pola = re.compile(rf"^({re.escape(k)}:\s*)([^#\n]*?)(\s*#.*)?$", re.M)
        if not pola.search(teks):
            raise ValueError(f"{k} tidak ada di batas-aman.yaml.")
        teks = pola.sub(lambda m: m.group(1) + nilai + (m.group(3) or ""), teks, count=1)
    import yaml
    a = yaml.safe_load(teks)
    if int(a["suhu_lanjut_c"]) >= int(a["suhu_jeda_c"]):
        raise ValueError("Suhu lanjut harus lebih rendah dari suhu jeda.")
    tmp = path.with_suffix(".tmp")
    tmp.write_text(teks, encoding="utf-8")
    os.replace(tmp, path)
    return baca_pengaturan()


# ---------------------------------------------------------------------------- info & file
def info(sensor_latar: SensorLatar) -> dict:
    try:
        from ..mesin import onnx
        mesin = onnx.tersedia()
    except Exception:
        mesin = ["cpu"]
    bench = _baca_json(jalur.BENCHMARK_LOKAL) or {}
    return {
        "versi": __version__,
        "preset": [{"nama": n, "deskripsi": (konfigurasi.preset(n).get("deskripsi") or "")}
                   for n in sorted(konfigurasi.daftar_nama(jalur.PRESET), key=lambda x: (x != "standar", x))],
        "branding": [{"nama": n, **{k: konfigurasi.branding(n).get(k) for k in ("judul", "credit")}}
                     for n in konfigurasi.daftar_nama(jalur.BRANDING)],
        "mesin": mesin,
        "kaggle_siap": bool(os.environ.get("KAGGLE_USERNAME")) and (
            konfigurasi.ada_rahasia("KAGGLE_API_TOKEN") or konfigurasi.ada_rahasia("KAGGLE_KEY")),
        "model_siap": model.siap("ddcolor"),
        "model_info": {"ukuran_mb": round(model.DAFTAR["ddcolor"].ukuran / 1e6),
                       "sumber": model.DAFTAR["ddcolor"].sumber, "lisensi": model.DAFTAR["ddcolor"].lisensi},
        "benchmark": {"rekomendasi": bench.get("rekomendasi"), "onnx_stabil": bench.get("onnx_stabil"),
                      "waktu": bench.get("waktu")},
        "sensor": sensor_latar.data,
    }


def daftar_video() -> list[dict]:
    hasil = []
    for folder in (jalur.MASUK, jalur.ROOT):
        if not folder.exists():
            continue
        for p in sorted(folder.iterdir()):
            if p.is_file() and p.suffix.lower() in EKSTENSI_VIDEO and "restored" not in p.stem:
                hasil.append({"path": str(p), "nama": p.name, "mb": round(p.stat().st_size / 1e6, 1),
                              "folder": "media/masuk" if folder == jalur.MASUK else "folder proyek"})
    return hasil


def probe_video(path: str) -> dict:
    p = Path(path).resolve()
    if not p.is_file():
        raise FileNotFoundError(path)
    i = ff.probe(p)
    return {"lebar": i["lebar"], "tinggi": i["tinggi"], "fps": float(i["fps"]), "durasi": i["durasi"],
            "frame": i["frame"], "ada_audio": i["ada_audio"], "mb": round(p.stat().st_size / 1e6, 1)}


def _boleh_dibuka(p: Path) -> bool:
    p = p.resolve()
    akar = [jalur.ROOT.resolve(), jalur.MEDIA.resolve()]
    return any(p == a or a in p.parents for a in akar)


def daftar_laporan() -> list[dict]:
    if not jalur.LAPORAN.exists():
        return []
    return [{"nama": p.name, "waktu": datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="minutes")}
            for p in sorted(jalur.LAPORAN.glob("*.md"), key=lambda x: x.stat().st_mtime, reverse=True)]


# ---------------------------------------------------------------------------- HTTP
class Penangan(BaseHTTPRequestHandler):
    server_version = "RestoreStudio"
    token = ""
    port = 0
    sensor_latar: SensorLatar = None

    def log_message(self, fmt, *args):   # senyap; galat dicatat lewat _galat
        pass

    # -- utilitas
    def _host_ok(self) -> bool:
        host = (self.headers.get("Host") or "").lower()
        return host in (f"127.0.0.1:{self.port}", f"localhost:{self.port}")

    def _kirim(self, kode, isi: bytes, tipe="application/json; charset=utf-8", cache=False):
        self.send_response(kode)
        self.send_header("Content-Type", tipe)
        self.send_header("Content-Length", str(len(isi)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "max-age=3600" if cache else "no-store")
        if tipe.startswith("text/html"):
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
                             "connect-src 'self'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(isi)

    def _json(self, data, kode=200):
        self._kirim(kode, json.dumps(data, ensure_ascii=False, default=str).encode("utf-8"))

    def _galat(self, kode, pesan):
        self._json({"galat": pesan}, kode)

    def _baca_body(self, batas=1_000_000) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        if n > batas:
            raise ValueError("Permintaan terlalu besar.")
        return json.loads(self.rfile.read(n) or b"{}")

    # -- GET
    def do_GET(self):
        if not self._host_ok():
            return self._galat(HTTPStatus.FORBIDDEN, "host tidak diizinkan")
        url = urlparse(self.path)
        jalur_url = unquote(url.path)
        q = parse_qs(url.query)
        try:
            if jalur_url in ("/", "/index.html"):
                html = (PUBLIC / "index.html").read_text(encoding="utf-8").replace("{{TOKEN}}", self.token)
                return self._kirim(200, html.encode("utf-8"), "text/html; charset=utf-8")
            if jalur_url.startswith("/api/"):
                return self._api_get(jalur_url[5:], q)
            return self._statis(jalur_url)
        except FileNotFoundError:
            self._galat(404, "tidak ditemukan")
        except ValueError as e:
            self._galat(400, str(e))
        except Exception as e:
            self._galat(500, f"{type(e).__name__}: {e}")

    def _statis(self, jalur_url):
        p = (PUBLIC / jalur_url.lstrip("/")).resolve()
        if PUBLIC.resolve() not in p.parents or not p.is_file():
            raise FileNotFoundError(jalur_url)
        tipe = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        if tipe.startswith("text/") or tipe in ("application/javascript",):
            tipe += "; charset=utf-8"
        self._kirim(200, p.read_bytes(), tipe)

    def _api_get(self, rute, q):
        bagian = rute.strip("/").split("/")
        if rute == "info":
            return self._json(info(self.sensor_latar))
        if rute == "sensor":
            return self._json(self.sensor_latar.data)
        if rute == "pekerjaan":
            return self._json(daftar_pekerjaan())
        if bagian[0] == "pekerjaan" and len(bagian) == 2:
            return self._json(detail_pekerjaan(bagian[1]))
        if bagian[0] == "thumb" and len(bagian) == 3:
            k = int(bagian[2].split(".")[0])
            p = thumbnail(bagian[1], k)
            if not p:
                raise FileNotFoundError("thumbnail")
            return self._kirim(200, p.read_bytes(), "image/jpeg", cache=True)   # URL berganti saat segmen jadi
        if rute == "video":
            return self._json(daftar_video())
        if rute == "probe":
            return self._json(probe_video(q.get("path", [""])[0]))
        if rute == "pengaturan":
            return self._json(baca_pengaturan())
        if rute == "laporan":
            return self._json(daftar_laporan())
        if bagian[0] == "laporan" and len(bagian) == 2:
            p = (jalur.LAPORAN / bagian[1]).resolve()
            if p.parent != jalur.LAPORAN.resolve() or p.suffix != ".md" or not p.exists():
                raise FileNotFoundError(bagian[1])
            return self._json({"nama": p.name, "isi": p.read_text(encoding="utf-8")})
        raise FileNotFoundError(rute)

    # -- POST / PUT (wajib token)
    def _token_ok(self) -> bool:
        return secrets.compare_digest(self.headers.get("X-RS-Token") or "", self.token)

    def do_POST(self):
        if not self._host_ok() or not self._token_ok():
            return self._galat(HTTPStatus.FORBIDDEN, "token/host tidak valid")
        rute = unquote(urlparse(self.path).path)[5:].strip("/")
        bagian = rute.split("/")
        try:
            if rute == "pekerjaan":
                return self._json(buat_pekerjaan(self._baca_body()))
            if bagian[0] == "pekerjaan" and len(bagian) == 3:
                return self._json(aksi_pekerjaan(bagian[1], bagian[2]))
            if rute == "pengaturan":
                return self._json(simpan_pengaturan(self._baca_body()))
            if rute == "buka":
                p = Path(self._baca_body().get("path", ""))
                if not p.exists() or not _boleh_dibuka(p):
                    raise ValueError("Path di luar folder proyek/media.")
                if os.name == "nt":
                    if p.is_file():
                        subprocess.Popen(["explorer", "/select,", str(p.resolve())])
                    else:
                        os.startfile(str(p.resolve()))
                return self._json({"ok": True})
            if rute == "kaggle/ambil":
                fid = str(self._baca_body().get("id", ""))
                if not re.fullmatch(r"[0-9a-f]{10}", fid):
                    raise ValueError("id tidak valid")
                log = jalur.KERJA / f"_kaggle-ambil-{fid}.log"
                return self._json({"pid": mulai_proses(["kaggle", "ambil", "--id", fid], log), "log": log.name})
            raise FileNotFoundError(rute)
        except FileNotFoundError as e:
            self._galat(404, f"tidak ditemukan: {e}")
        except ValueError as e:
            self._galat(400, str(e))
        except Exception as e:
            self._galat(500, f"{type(e).__name__}: {e}")

    def do_PUT(self):
        """Unggah video ke media/masuk (dipakai saat file diseret ke jendela)."""
        if not self._host_ok() or not self._token_ok():
            return self._galat(HTTPStatus.FORBIDDEN, "token/host tidak valid")
        try:
            url = urlparse(self.path)
            if url.path != "/api/unggah":
                raise FileNotFoundError(url.path)
            nama = Path(parse_qs(url.query).get("nama", [""])[0]).name
            if not nama or Path(nama).suffix.lower() not in EKSTENSI_VIDEO:
                raise ValueError("Hanya file video.")
            jalur.MASUK.mkdir(parents=True, exist_ok=True)
            dst = jalur.MASUK / nama
            if dst.exists():
                dst = jalur.MASUK / f"{Path(nama).stem} ({datetime.now():%H%M%S}){Path(nama).suffix}"
            n = int(self.headers.get("Content-Length") or 0)
            if n <= 0 or n > 20_000_000_000:
                raise ValueError("Ukuran file tidak valid.")
            tmp = dst.with_suffix(dst.suffix + ".part")
            sisa = n
            with open(tmp, "wb") as fh:
                while sisa > 0:
                    blok = self.rfile.read(min(1 << 20, sisa))
                    if not blok:
                        raise ValueError("Unggahan terputus.")
                    fh.write(blok)
                    sisa -= len(blok)
            os.replace(tmp, dst)
            self._json({"path": str(dst), "nama": dst.name})
        except FileNotFoundError:
            self._galat(404, "tidak ditemukan")
        except ValueError as e:
            self._galat(400, str(e))


def cari_port(mulai=8765) -> int:
    import socket
    for port in range(mulai, mulai + 50):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError("Tidak ada port kosong.")


def buat_server(port: int | None = None) -> tuple[ThreadingHTTPServer, str]:
    konfigurasi.muat_env()
    jalur.pastikan_folder()
    port = port or cari_port()
    Penangan.token = secrets.token_urlsafe(24)
    Penangan.port = port
    Penangan.sensor_latar = SensorLatar()
    threading.Thread(target=lambda: info(Penangan.sensor_latar), daemon=True).start()   # panaskan impor onnx
    srv = ThreadingHTTPServer(("127.0.0.1", port), Penangan)
    srv.daemon_threads = True
    return srv, f"http://127.0.0.1:{port}/"
