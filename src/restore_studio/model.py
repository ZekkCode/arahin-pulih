"""Daftar model AI + download yang aman (sumber resmi, ukuran ditampilkan, checksum diverifikasi).

Aturan: setiap model WAJIB punya url resmi, ukuran, dan checksum. Jangan menambah model tanpa ketiganya.
"""
import sys
import urllib.request
import zlib
from dataclasses import dataclass

from . import jalur


@dataclass(frozen=True)
class Model:
    nama: str
    file: str
    url: str
    ukuran: int        # byte
    crc32: str         # checksum yang dipublikasikan sumber resmi
    sumber: str
    lisensi: str

    @property
    def path(self):
        return jalur.MODEL / self.file


DAFTAR = {
    "ddcolor": Model(
        nama="ddcolor", file="ddcolor.onnx",
        url="https://github.com/facefusion/facefusion-assets/releases/download/models-3.0.0/ddcolor.onnx",
        ukuran=980_103_562, crc32="cab3b659",
        sumber="GitHub facefusion/facefusion-assets (rilis models-3.0.0)",
        lisensi="Apache-2.0 (DDColor, piddnad/DDColor)"),
}


def crc32_file(path) -> str:
    c = 0
    with open(path, "rb") as f:
        for blok in iter(lambda: f.read(1 << 24), b""):
            c = zlib.crc32(blok, c)
    return format(c, "08x")


def siap(nama: str) -> bool:
    m = DAFTAR[nama]
    return m.path.exists() and m.path.stat().st_size == m.ukuran


def pastikan(nama: str, tanya=None, verifikasi: bool = False):
    """Pastikan model ada. Kalau belum: tampilkan sumber + ukuran, minta persetujuan, download, cek checksum."""
    m = DAFTAR[nama]
    if siap(nama):
        if verifikasi and crc32_file(m.path) != m.crc32:
            raise RuntimeError(f"Checksum {m.file} tidak cocok. Hapus file itu lalu jalankan lagi.")
        return m.path
    pesan = (f"Model '{m.nama}' belum ada.\n  Sumber : {m.sumber}\n  Ukuran : {m.ukuran / 1e6:.0f} MB\n"
             f"  Lisensi: {m.lisensi}\n  Simpan : {m.path}\nDownload sekarang?")
    if tanya is not None and not tanya(pesan):
        raise RuntimeError(f"Download model '{m.nama}' dibatalkan.")
    jalur.MODEL.mkdir(parents=True, exist_ok=True)
    tmp = m.path.with_suffix(".part")

    def hook(blok, ukuran_blok, total):
        if total > 0:
            print(f"\r  download {min(100, blok * ukuran_blok * 100 // total):3d}%", end="", flush=True)
    urllib.request.urlretrieve(m.url, tmp, hook)
    print()
    got = crc32_file(tmp)
    if got != m.crc32:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"Checksum download tidak cocok ({got} != {m.crc32}). File dihapus.")
    tmp.replace(m.path)
    return m.path


def tanya_terminal(pesan: str) -> bool:
    if not sys.stdin or not sys.stdin.isatty():
        print(pesan + " (tidak ada terminal interaktif -> dibatalkan)")
        return False
    return input(pesan + " [y/N] ").strip().lower() in ("y", "ya", "yes")
