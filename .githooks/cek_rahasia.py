"""Tolak commit yang memuat .env, media, model, atau string yang mirip kunci API.
Tidak pernah mencetak nilai yang dicurigai — hanya nama file dan nomor baris."""
import re
import subprocess
import sys

TERLARANG = re.compile(r"(^|/)(\.env(\..*)?|kaggle\.json|access_token(\.txt)?)$|\.(mp4|mov|mkv|avi|webm|onnx|pth|safetensors|bin)$", re.I)
BOLEH = re.compile(r"(^|/)\.env\.example$")
POLA = [
    ("token Kaggle/umum (KAGGLE_*=nilai)", re.compile(r"KAGGLE_(API_TOKEN|KEY)\s*[=:]\s*['\"]?[A-Za-z0-9_\-]{16,}")),
    ("kunci gaya 'key': '<32 hex>'", re.compile(r"[\"']key[\"']\s*:\s*[\"'][0-9a-f]{32}[\"']", re.I)),
    ("token GitHub", re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}")),
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
]


def main() -> int:
    file = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"],
                          capture_output=True, text=True).stdout.split()
    masalah = []
    for f in file:
        if TERLARANG.search(f) and not BOLEH.search(f):
            masalah.append(f"{f}: jenis file ini tidak boleh di-commit")
            continue
        isi = subprocess.run(["git", "show", f":{f}"], capture_output=True).stdout
        if b"\0" in isi[:4096]:
            continue
        for no, baris in enumerate(isi.decode("utf-8", "ignore").splitlines(), 1):
            for nama, pola in POLA:
                if pola.search(baris):
                    masalah.append(f"{f}:{no}: mirip {nama} (nilai disembunyikan)")
    if masalah:
        print("COMMIT DITOLAK oleh .githooks/cek_rahasia.py:")
        for m in masalah:
            print("  -", m)
        print("Keluarkan file/nilai itu dari commit. Kalau ini salah deteksi, perbaiki polanya di hook.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
