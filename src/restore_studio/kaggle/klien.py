"""Mengirim pekerjaan ke GPU T4 Kaggle lewat Kaggle CLI, memantau, mengambil hasil, dan membersihkan.

Alur (keputusan desain Q5, Q6, Q20):
  1. siapkan paket di media/kerja/kaggle-<nama>-<id>/ (dataset: video + kode + job.json; kernel: skrip)
  2. TANYA pemilik sekali: upload privat + pakai kuota GPU + hapus otomatis di Kaggle setelah diunduh
  3. kaggle datasets create (privat) -> tunggu siap -> kaggle kernels push --accelerator NvidiaTeslaT4
  4. 'kaggle status' memantau; gagal -> coba ulang SEKALI; gagal lagi -> beri tahu, tawarkan laptop
  5. 'kaggle ambil' mengunduh hasil, menambah judul di laptop (font tidak diunggah), lalu menghapus
     dataset + notebook di Kaggle (sesuai persetujuan awal). Salinan lokal selalu disimpan.
Nilai token tidak pernah dicetak.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
from datetime import datetime
from pathlib import Path

from .. import jalur, konfigurasi
from ..langkah import judul as judul_mod
from ..mesin import ffmpeg as ff

AKSELERATOR = "NvidiaTeslaT4"
FILE_STATUS = "status-kaggle.json"


# ---------------------------------------------------------------------------- dasar
def _exe() -> str:
    lokal = Path(sys.executable).parent / ("kaggle.exe" if os.name == "nt" else "kaggle")
    return str(lokal) if lokal.exists() else "kaggle"


def _k(*args, cek=True) -> subprocess.CompletedProcess:
    konfigurasi.muat_env()
    r = subprocess.run([_exe(), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if cek and r.returncode != 0:
        pesan = (r.stderr or r.stdout).strip()[-600:]
        raise RuntimeError(f"kaggle {' '.join(args[:2])} gagal: {pesan}")
    return r


def username() -> str:
    konfigurasi.muat_env()
    u = os.environ.get("KAGGLE_USERNAME", "").strip()
    token = konfigurasi.ada_rahasia("KAGGLE_API_TOKEN") or konfigurasi.ada_rahasia("KAGGLE_KEY")
    if not u or not token:
        raise konfigurasi.KesalahanKonfigurasi(
            "Kredensial Kaggle belum lengkap di .env (perlu KAGGLE_USERNAME dan KAGGLE_API_TOKEN). "
            "Salin .env.example menjadi .env lalu ikuti petunjuk di dalamnya.")
    return u


def _tulis(path: Path, data: dict):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def _tanya(pesan: str) -> bool:
    try:
        return input(f"{pesan} [y/N]: ").strip().lower() in ("y", "ya", "yes")
    except EOFError:
        return False


def kuota() -> str:
    r = _k("quota", cek=False)
    return (r.stdout or r.stderr).strip()


# ---------------------------------------------------------------------------- paket
def _zip_kode(dst: Path):
    src = Path(__file__).resolve().parents[1]          # src/restore_studio
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
        for f in src.rglob("*.py"):
            z.write(f, Path("src") / "restore_studio" / f.relative_to(src))
        for folder in ("preset", "pengaturan", "branding"):
            for f in (jalur.ROOT / folder).glob("*.yaml"):
                z.write(f, Path(folder) / f.name)


def siapkan_paket(sumber: Path, nama_preset: str, branding: dict | None, mulai, durasi, user: str) -> Path:
    preset = konfigurasi.preset(nama_preset)
    st = sumber.stat()
    kunci = json.dumps({"s": str(sumber), "u": st.st_size, "m": int(st.st_mtime), "p": preset,
                        "mulai": mulai, "durasi": durasi}, sort_keys=True)
    jid = hashlib.sha1(kunci.encode()).hexdigest()[:10]
    folder = jalur.KERJA / f"kaggle-{sumber.stem}-{jid}"
    d_data, d_kernel = folder / "dataset", folder / "kernel"
    d_data.mkdir(parents=True, exist_ok=True)
    d_kernel.mkdir(parents=True, exist_ok=True)
    info = ff.probe(sumber)

    file_video = "video" + sumber.suffix.lower()        # nama aman (tanpa '&', spasi)
    if not (d_data / file_video).exists():
        shutil.copyfile(sumber, d_data / file_video)
    _zip_kode(d_data / "kode.zip")
    job = {"id": jid, "nama_sumber": sumber.name, "file_video": file_video, "preset_nama": nama_preset,
           "mulai": mulai, "durasi": durasi}
    _tulis(d_data / "job.json", job)
    slug_data = f"rs-job-{jid}"
    _tulis(d_data / "dataset-metadata.json",
           {"title": f"Restore Studio job {jid}", "id": f"{user}/{slug_data}", "licenses": [{"name": "unknown"}]})

    shutil.copyfile(Path(__file__).with_name("kernel_run.py"), d_kernel / "run.py")
    slug_kernel = f"rs-run-{jid}"
    _tulis(d_kernel / "kernel-metadata.json", {
        "id": f"{user}/{slug_kernel}", "title": f"rs-run-{jid}", "code_file": "run.py",
        "language": "python", "kernel_type": "script", "is_private": "true",
        "enable_gpu": "true", "enable_tpu": "false", "enable_internet": "true",
        "dataset_sources": [f"{user}/{slug_data}"], "competition_sources": [], "kernel_sources": [],
        "model_sources": []})

    path_status = folder / FILE_STATUS
    if not path_status.exists():
        _tulis(path_status, {
            "id": jid, "sumber": str(sumber), "preset": nama_preset, "branding": branding,
            "dataset": f"{user}/{slug_data}", "kernel": f"{user}/{slug_kernel}",
            "tinggi_sumber": info["tinggi"], "lebar_sumber": info["lebar"],
            "keadaan": "disiapkan", "percobaan": 0, "dibuat": datetime.now().isoformat(timespec="seconds"),
            "mulai": mulai, "durasi": durasi})
    return folder


def _ukuran_mb(folder: Path) -> float:
    return sum(f.stat().st_size for f in folder.rglob("*") if f.is_file()) / 1e6


# ---------------------------------------------------------------------------- kirim
def kirim(folder: Path, setuju: bool = False, log=print) -> dict:
    path_status = folder / FILE_STATUS
    s = json.loads(path_status.read_text(encoding="utf-8"))
    if s["keadaan"] in ("dikirim", "selesai-diambil"):
        log(f"Pekerjaan {s['id']} sudah {s['keadaan']}. Pakai: kaggle status / kaggle ambil")
        return s
    mb = _ukuran_mb(folder / "dataset")
    if not setuju:
        log("")
        log("Kirim ke Kaggle?")
        log(f"  - upload {mb:.0f} MB sebagai dataset PRIVAT ({s['dataset']})")
        log(f"  - jalankan notebook privat dengan GPU T4 (memakai kuota GPU mingguanmu)")
        log("  - setelah hasil diunduh: dataset + notebook DIHAPUS dari Kaggle, salinan lokal disimpan")
        log("  - perkiraan lama di T4: BELUM DIUKUR (pekerjaan pertama akan menjadi patokan)")
        log("Kuota saat ini:\n" + kuota())
        if not _tanya("Lanjut"):
            log("Dibatalkan. Tidak ada yang diupload.")
            return s
    s["disetujui"] = datetime.now().isoformat(timespec="seconds")
    _tulis(path_status, s)

    if s["keadaan"] == "disiapkan":
        log("Mengupload dataset privat...")
        r = _k("datasets", "status", s["dataset"], cek=False)
        if "ready" not in (r.stdout or "").lower():
            _k("datasets", "create", "-p", str(folder / "dataset"), "-q")
        for _ in range(60):
            r = _k("datasets", "status", s["dataset"], cek=False)
            if "ready" in (r.stdout or "").lower():
                break
            time.sleep(10)
        else:
            raise RuntimeError("Dataset belum siap setelah 10 menit. Coba lagi nanti: kaggle status")
        s["keadaan"] = "dataset-siap"
        _tulis(path_status, s)
    return _push(folder, s, log)


def _push(folder: Path, s: dict, log=print) -> dict:
    log(f"Menjalankan notebook di GPU T4 ({s['kernel']})...")
    _k("kernels", "push", "-p", str(folder / "kernel"), "--accelerator", AKSELERATOR)
    s["percobaan"] = int(s.get("percobaan", 0)) + 1
    s["keadaan"] = "dikirim"
    s["dikirim"] = datetime.now().isoformat(timespec="seconds")
    _tulis(folder / FILE_STATUS, s)
    log("Terkirim. Laptop boleh dimatikan; Kaggle tetap bekerja.")
    log("Cek:   peluncur\\_python.bat kaggle status")
    log("Ambil: peluncur\\_python.bat kaggle ambil")
    return s


# ---------------------------------------------------------------------------- pantau / ambil
def _semua() -> list[Path]:
    return sorted(jalur.KERJA.glob(f"kaggle-*/{FILE_STATUS}")) if jalur.KERJA.exists() else []


def keadaan_kernel(kernel: str) -> str:
    teks = (_k("kernels", "status", kernel, cek=False).stdout or "").upper()
    for k in ("COMPLETE", "ERROR", "CANCEL", "RUNNING", "QUEUED"):
        if k in teks:
            return k.lower()
    return "tidak-diketahui"


def status(log=print):
    daftar = _semua()
    if not daftar:
        log("Belum ada pekerjaan Kaggle.")
        return
    for p in daftar:
        s = json.loads(p.read_text(encoding="utf-8"))
        k = keadaan_kernel(s["kernel"]) if s["keadaan"] == "dikirim" else "-"
        log(f"{s['id']}  {s['keadaan']:<15} kaggle={k:<10} percobaan={s.get('percobaan', 0)}  {Path(s['sumber']).name}")


def ambil(jid: str | None = None, log=print):
    for p in _semua():
        s = json.loads(p.read_text(encoding="utf-8"))
        if (jid and s["id"] != jid) or s["keadaan"] != "dikirim":
            continue
        folder = p.parent
        k = keadaan_kernel(s["kernel"])
        log(f"{s['id']}: status Kaggle = {k}")
        if k in ("error", "cancel"):
            if int(s.get("percobaan", 0)) < 2:
                log("Gagal di Kaggle. Mencoba ulang SEKALI (keputusan Q20)...")
                _push(folder, s, log)
            else:
                s["keadaan"] = "gagal"
                _tulis(p, s)
                log("Gagal lagi di Kaggle. Log ada di halaman notebook di kaggle.com.")
                log("Mau dikerjakan di laptop saja? (laptop harus dicas) Jalankan:")
                log(f'  peluncur\\_python.bat jalankan "{s["sumber"]}" --preset {s["preset"]}')
            continue
        if k != "complete":
            continue
        unduh = folder / "unduhan"
        unduh.mkdir(exist_ok=True)
        log("Mengunduh hasil...")
        _k("kernels", "output", s["kernel"], "-p", str(unduh), "-o", "-q")
        hasil = unduh / "hasil.mp4"
        if not hasil.exists():
            log("hasil.mp4 tidak ada di output notebook. Cek log-kaggle.txt di folder unduhan.")
            continue
        tag = " [tes]" if (s.get("mulai") or s.get("durasi")) else ""
        dst = jalur.HASIL / f"{Path(s['sumber']).stem} - restored (kaggle){tag}.mp4"
        jalur.HASIL.mkdir(parents=True, exist_ok=True)
        if s.get("branding"):
            log("Menambahkan judul di laptop...")
            tambah_judul(hasil, dst, s["branding"], s, folder)
        else:
            shutil.copyfile(hasil, dst)
        for nama in ("laporan-kaggle.md", "log-kaggle.txt"):
            if (unduh / nama).exists():
                shutil.copyfile(unduh / nama, jalur.LAPORAN / f"{Path(s['sumber']).stem}-{s['id']}-{nama}")
        s["keadaan"] = "selesai-diambil"
        s["hasil"] = str(dst)
        s["diambil"] = datetime.now().isoformat(timespec="seconds")
        _tulis(p, s)
        log(f"Hasil: {dst}")
        bersihkan_kaggle(s, log)   # sudah disetujui saat pengiriman (lihat kirim())


def bersihkan_kaggle(s: dict, log=print):
    for jenis, ref in (("kernels", s["kernel"]), ("datasets", s["dataset"])):
        r = _k(jenis, "delete", ref, "-y", cek=False)
        log(f"  hapus {jenis[:-1]} {ref} di Kaggle: {'ok' if r.returncode == 0 else 'gagal (hapus manual di kaggle.com)'}")


def tambah_judul(src: Path, dst: Path, branding: dict, s: dict, folder: Path):
    info = ff.probe(src)
    wil = None
    sp = folder / "unduhan" / "status-pekerjaan.json"
    if sp.exists():
        wil = json.loads(sp.read_text(encoding="utf-8")).get("wilayah")
    film_bawah = (wil[1] + wil[3]) / s["tinggi_sumber"] if wil else 1.0
    tmp = folder / "judul"
    tmp.mkdir(exist_ok=True)
    f = judul_mod.filter_judul(branding, tmp, info["lebar"], info["tinggi"], film_bawah, 0.0)
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(src.resolve()), "-vf", ",".join(f),
           "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p",
           "-c:a", "copy", "-movflags", "+faststart", str(dst.resolve())]
    flag = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0) if os.name == "nt" else 0
    subprocess.run(cmd, cwd=str(tmp), check=True, creationflags=flag)


# ---------------------------------------------------------------------------- CLI
def _branding(a):
    b = konfigurasi.branding(a.branding) if getattr(a, "branding", None) else None
    if getattr(a, "judul", None) or getattr(a, "credit", None):
        b = dict(b or {"nama": "kustom"})
        if a.judul:
            b["judul"] = a.judul
        if a.credit:
            b["credit"] = a.credit
    return b


def jalankan_dari_cli(a):
    user = username()
    sumber = Path(a.video).resolve()
    if not sumber.exists():
        raise FileNotFoundError(sumber)
    folder = siapkan_paket(sumber, a.preset, _branding(a), a.mulai, a.durasi, user)
    print(f"Paket disiapkan: {folder}  ({_ukuran_mb(folder / 'dataset'):.0f} MB)")
    if getattr(a, "siapkan_saja", False):
        print("Mode --siapkan-saja: tidak ada yang diupload.")
        return
    kirim(folder, setuju=a.ya)
