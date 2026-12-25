"""Semua lokasi folder/file proyek di satu tempat (supaya tidak ada path yang di-hardcode di modul lain)."""
import os
from pathlib import Path

# root repo = dua tingkat di atas file ini (src/restore_studio/jalur.py)
ROOT = Path(os.environ.get("RESTORE_STUDIO_ROOT", Path(__file__).resolve().parents[2]))

PENGATURAN = ROOT / "pengaturan"
PRESET = ROOT / "preset"
BRANDING = ROOT / "branding"
PUBLIC = ROOT / "public"

MEDIA = Path(os.environ.get("RESTORE_STUDIO_MEDIA", ROOT / "media"))
MASUK = MEDIA / "masuk"
HASIL = MEDIA / "hasil"
SIAP_PUBLISH = MEDIA / "siap-publish"
KERJA = MEDIA / "kerja"
LAPORAN = MEDIA / "laporan"

# model AI disimpan di luar repo (besar, tidak boleh masuk git).
# Default memakai folder lama supaya model yang sudah di-download tidak perlu di-download ulang.
MODEL = Path(os.environ.get("RESTORE_STUDIO_MODELS", Path.home() / ".video-restore" / "models"))

# hasil benchmark khusus mesin ini (diabaikan git)
BENCHMARK_LOKAL = PENGATURAN / "benchmark-lokal.json"


def pastikan_folder():
    for p in (MASUK, HASIL, SIAP_PUBLISH, KERJA, LAPORAN, MODEL):
        p.mkdir(parents=True, exist_ok=True)
