"""Filter drawtext untuk judul + credit (opsional, per pekerjaan - tidak pernah dipaksa preset)."""
import os
import shutil
import sys
from pathlib import Path


def folder_font() -> Path:
    if sys.platform == "win32":
        return Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    return Path("/usr/share/fonts")


def cari_font(nama: str) -> Path:
    p = Path(nama)
    if p.is_absolute() and p.exists():
        return p
    kandidat = [folder_font() / nama] + list(folder_font().rglob(nama))[:1]
    for k in kandidat:
        if k.exists():
            return k
    raise FileNotFoundError(f"Font tidak ditemukan: {nama}")


def filter_judul(branding: dict | None, folder_kerja: Path, W: int, H: int,
                 film_bawah: float, offset_detik: float) -> list[str]:
    """Kembalikan daftar filter drawtext. Font & teks disalin ke folder kerja dan dirujuk dengan nama
    pendek (encoder dijalankan dengan cwd=folder_kerja) supaya tidak ada masalah escape path Windows.
    offset_detik = waktu mulai segmen, supaya efek fade-in hanya terjadi di awal video, bukan tiap segmen."""
    if not branding or not (branding.get("judul") or branding.get("credit")):
        return []
    if branding.get("posisi_y") is not None:
        cy = float(branding["posisi_y"])
    elif film_bawah < 0.82:
        cy = film_bawah + (1 - film_bawah) * 0.38   # di tengah bar hitam bawah film
    else:
        cy = 0.86
    t_size = int(W * float(branding.get("ukuran", 0.07)))
    c_size = int(t_size * 0.55)
    t = f"(t+{offset_detik:.3f})"
    fade = f"alpha='if(lt({t},0.3),0,if(lt({t},1.3),{t}-0.3,1))'"
    y_judul = int(H * cy - (t_size + c_size * 1.4) / 2)
    out = []
    for jenis, teks, font, ukuran, warna, y in (
            ("judul", branding.get("judul"), branding.get("font_judul", "georgiab.ttf"), t_size,
             branding.get("warna_judul", "0xF3E6C8"), y_judul),
            ("credit", branding.get("credit"), branding.get("font_credit", "segoeuib.ttf"), c_size,
             branding.get("warna_credit", "0xD6B46A"), int(y_judul + t_size * 1.35))):
        if not teks:
            continue
        shutil.copyfile(cari_font(font), folder_kerja / f"{jenis}.ttf")
        (folder_kerja / f"{jenis}.txt").write_text(str(teks), encoding="utf-8")
        sh = max(2, ukuran // 18)
        out.append(f"drawtext=fontfile={jenis}.ttf:textfile={jenis}.txt:fontsize={ukuran}:fontcolor={warna}:"
                   f"x=(w-text_w)/2:y={y}:shadowcolor=black@0.85:shadowx={sh}:shadowy={sh}:{fade}")
    return out
