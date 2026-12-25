"""Membaca pengaturan (YAML), preset, branding, dan file .env.

Aturan keamanan: nilai rahasia dari .env TIDAK PERNAH dicetak. Gunakan `ada_rahasia()` untuk mengecek.
"""
import os
from pathlib import Path

import yaml

from . import jalur


class KesalahanKonfigurasi(Exception):
    pass


def baca_yaml(path: Path) -> dict:
    if not path.exists():
        raise KesalahanKonfigurasi(f"File pengaturan tidak ditemukan: {path}")
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    if not isinstance(data, dict):
        raise KesalahanKonfigurasi(f"Isi {path.name} harus berupa pasangan kunci: nilai")
    return data


def batas_aman() -> dict:
    return baca_yaml(jalur.PENGATURAN / "batas-aman.yaml")


def daftar_nama(folder: Path) -> list[str]:
    return sorted(p.stem for p in folder.glob("*.yaml"))


def preset(nama: str) -> dict:
    p = jalur.PRESET / f"{nama}.yaml"
    if not p.exists():
        raise KesalahanKonfigurasi(
            f"Preset '{nama}' tidak ada. Pilihan: {', '.join(daftar_nama(jalur.PRESET))}")
    return baca_yaml(p)


def branding(nama: str) -> dict:
    p = jalur.BRANDING / f"{nama}.yaml"
    if not p.exists():
        raise KesalahanKonfigurasi(
            f"Branding '{nama}' tidak ada. Pilihan: {', '.join(daftar_nama(jalur.BRANDING))}")
    return baca_yaml(p)


# ----------------------------------------------------------------------------- .env
_ENV_DIMUAT = False


def muat_env(path: Path | None = None):
    """Muat .env ke os.environ (tanpa menimpa variabel yang sudah ada). Format: KUNCI=nilai."""
    global _ENV_DIMUAT
    path = path or (jalur.ROOT / ".env")
    if _ENV_DIMUAT or not path.exists():
        _ENV_DIMUAT = True
        return
    for baris in path.read_text(encoding="utf-8").splitlines():
        baris = baris.strip()
        if not baris or baris.startswith("#") or "=" not in baris:
            continue
        k, v = baris.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v
    _ENV_DIMUAT = True


def ada_rahasia(nama: str) -> bool:
    muat_env()
    return bool(os.environ.get(nama))
