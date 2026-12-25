"""Membaca kondisi laptop: suhu CPU, status charger, beban CPU.

Fakta terverifikasi di laptop pemilik (Ryzen 5 3500U + Vega 8, Windows 11, 2026-12-25):
- Suhu "cpuz" dari perf counter "Thermal Zone Information" terbaca tanpa admin, TAPI hampir statis
  (343 -> 344 K setelah 40 detik beban penuh). Jadi hanya pelengkap, bukan indikator utama.
- Sensor GPU ("gfxz") tidak valid; Vega 8 satu chip dengan CPU.
- Indikator utama panas = throttling: "% Processor Performance" turun jauh saat CPU dibebani.
Semua fungsi mengembalikan None kalau sensor tidak tersedia (jangan pernah mengarang angka).
"""
import csv
import io
import subprocess
import sys
import time

import psutil

_cache = {"suhu": (0.0, None)}


def suhu_cpu(maks_umur_detik: float = 5.0) -> float | None:
    """Suhu CPU dalam °C, atau None kalau tidak terbaca."""
    t, nilai = _cache["suhu"]
    if time.time() - t < maks_umur_detik:
        return nilai
    nilai = _baca_suhu_windows() if sys.platform == "win32" else _baca_suhu_psutil()
    _cache["suhu"] = (time.time(), nilai)
    return nilai


def _baca_suhu_windows() -> float | None:
    try:
        out = subprocess.run(
            ["typeperf", r"\Thermal Zone Information(*)\Temperature", "-sc", "1"],
            capture_output=True, text=True, timeout=15,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    except Exception:
        return None
    baris = [r for r in csv.reader(io.StringIO(out)) if r]
    if len(baris) < 2:
        return None
    header, data = baris[0], baris[1]
    kandidat = {}
    for nama, val in zip(header[1:], data[1:]):
        try:
            c = float(val) - 273.15  # Kelvin -> Celsius
        except ValueError:
            continue
        if 5 < c < 125:  # buang sensor yang tidak valid
            kandidat[nama.lower()] = c
    if not kandidat:
        return None
    for nama, c in kandidat.items():
        if "cpuz" in nama:
            return round(c, 1)
    return round(max(kandidat.values()), 1)


def _baca_suhu_psutil() -> float | None:
    try:
        temps = psutil.sensors_temperatures()
    except Exception:
        return None
    nilai = [t.current for daftar in temps.values() for t in daftar if t.current]
    return round(max(nilai), 1) if nilai else None


def performa_cpu() -> float | None:
    """% Processor Performance (100 = frekuensi dasar; >100 = boost; turun jauh di bawah 100 saat
    throttling karena panas/daya). Terverifikasi di laptop pemilik: idle 105-125 %, beban penuh 92-99 %.
    Dipakai sebagai indikator panas UTAMA karena sensor suhu ACPI laptop ini hampir statis."""
    if sys.platform != "win32":
        return None
    try:
        out = subprocess.run(
            ["typeperf", r"\Processor Information(_Total)\% Processor Performance", "-sc", "1"],
            capture_output=True, text=True, timeout=15,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        baris = [r for r in csv.reader(io.StringIO(out)) if r]
        return round(float(baris[1][1]), 1)
    except Exception:
        return None


def dicas() -> bool | None:
    """True = tersambung charger, False = pakai baterai, None = tidak ada baterai (PC) / tak terbaca."""
    try:
        b = psutil.sensors_battery()
    except Exception:
        return None
    if b is None:
        return None
    return bool(b.power_plugged)


def persen_baterai() -> int | None:
    try:
        b = psutil.sensors_battery()
        return int(b.percent) if b else None
    except Exception:
        return None


def beban_cpu() -> float:
    return psutil.cpu_percent(interval=0.5)


def ringkasan() -> dict:
    return {
        "suhu_cpu_c": suhu_cpu(0),
        "performa_cpu_persen": performa_cpu(),
        "dicas": dicas(),
        "baterai_persen": persen_baterai(),
        "beban_cpu_persen": beban_cpu(),
        "jumlah_thread": psutil.cpu_count(logical=True),
    }
