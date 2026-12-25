"""Skrip yang dijalankan DI KAGGLE (bukan di laptop). Dikirim sebagai code_file notebook script.

Isi dataset pekerjaan (privat): video.<ext>, kode.zip (src/restore_studio), job.json.
Hasil di /kaggle/working: hasil.mp4, status-pekerjaan.json, laporan-kaggle.md, log-kaggle.txt.
CATATAN: belum pernah dijalankan sungguhan di Kaggle sampai pemilik mengisi .env dan menyetujui
run pertama. Bagian pemasangan onnxruntime-gpu dan ffmpeg adalah yang paling mungkin perlu disesuaikan.
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import time
import zipfile

KERJA = "/kaggle/working"
LOG = os.path.join(KERJA, "log-kaggle.txt")


def log(pesan):
    baris = f"[{time.strftime('%H:%M:%S')}] {pesan}"
    print(baris, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(baris + "\n")


def sh(cmd, **kw):
    log("$ " + " ".join(cmd))
    return subprocess.run(cmd, check=True, **kw)


def cari_input():
    kandidat = glob.glob("/kaggle/input/**/job.json", recursive=True)
    if not kandidat:
        raise SystemExit("job.json tidak ditemukan di /kaggle/input (dataset pekerjaan belum terpasang?)")
    return os.path.dirname(kandidat[0])


def siapkan_cuda():
    """Pasang onnxruntime-gpu dan pastikan CUDA benar-benar dipakai. Kalau gagal: berhenti cepat
    supaya kuota GPU tidak terbuang untuk menjalankan model di CPU."""
    sh([sys.executable, "-m", "pip", "install", "-q", "onnxruntime-gpu==1.24.4", "pyyaml", "psutil"])

    def cuda_ok():
        r = subprocess.run([sys.executable, "-c",
                            "import onnxruntime as o\n"
                            "try:\n    o.preload_dlls()\nexcept Exception:\n    pass\n"
                            "print('CUDAExecutionProvider' in o.get_available_providers())"],
                           capture_output=True, text=True)
        return r.stdout.strip().endswith("True")
    if not cuda_ok():
        log("CUDA belum tersedia, mencoba paket runtime CUDA/cuDNN dari pip...")
        sh([sys.executable, "-m", "pip", "install", "-q", "onnxruntime-gpu[cuda,cudnn]==1.24.4"])
    if not cuda_ok():
        raise SystemExit("GAGAL: onnxruntime tidak bisa memakai CUDA di sesi ini. Berhenti supaya kuota GPU "
                         "tidak terbuang. Pastikan notebook memakai akselerator GPU T4.")
    log("CUDA siap.")


def siapkan_ffmpeg():
    if shutil.which("ffmpeg") and shutil.which("ffprobe"):
        return
    log("ffmpeg tidak ada, memasang lewat apt...")
    sh(["apt-get", "-qq", "update"])
    sh(["apt-get", "-qq", "install", "-y", "ffmpeg"])


def main():
    t0 = time.time()
    masuk = cari_input()
    job = json.load(open(os.path.join(masuk, "job.json"), encoding="utf-8"))
    log(f"Pekerjaan {job['id']} - {job['nama_sumber']}")
    siapkan_ffmpeg()
    siapkan_cuda()

    kode = "/tmp/rs-kode"
    with zipfile.ZipFile(os.path.join(masuk, "kode.zip")) as z:
        z.extractall(kode)
    env = dict(os.environ, PYTHONPATH=os.path.join(kode, "src"), RESTORE_STUDIO_ROOT=kode,
               RESTORE_STUDIO_MEDIA="/tmp/rs-media", RESTORE_STUDIO_MODELS="/tmp/rs-model",
               PYTHONUNBUFFERED="1")
    video = os.path.join(masuk, job["file_video"])
    cmd = [sys.executable, "-m", "restore_studio", "jalankan", video, "--preset", job["preset_nama"],
           "--mesin", "cuda", "--ffmpeg", "cpu", "--cloud", "--ya", "--keluaran", os.path.join(KERJA, "hasil.mp4")]
    if job.get("mulai") is not None:
        cmd += ["--mulai", str(job["mulai"])]
    if job.get("durasi") is not None:
        cmd += ["--durasi", str(job["durasi"])]
    sh(cmd, env=env)

    for st in glob.glob("/tmp/rs-media/kerja/*/status.json"):
        shutil.copyfile(st, os.path.join(KERJA, "status-pekerjaan.json"))
    for lap in glob.glob("/tmp/rs-media/laporan/*.md"):
        shutil.copyfile(lap, os.path.join(KERJA, "laporan-kaggle.md"))
    log(f"SELESAI dalam {(time.time() - t0) / 60:.1f} menit")


if __name__ == "__main__":
    main()
