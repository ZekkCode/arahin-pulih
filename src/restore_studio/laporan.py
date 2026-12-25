"""Laporan per pekerjaan (Markdown untuk dibaca + JSON untuk mesin/GUI) di media/laporan/."""
import json
from datetime import datetime

from . import jalur


def tulis(pekerjaan) -> str:
    s = pekerjaan.status
    jalur.LAPORAN.mkdir(parents=True, exist_ok=True)
    dasar = jalur.LAPORAN / f"{pekerjaan.sumber.stem}-{pekerjaan.id}"
    (dasar.with_suffix(".json")).write_text(json.dumps(s, indent=2, ensure_ascii=False, default=str), encoding="utf-8")

    info = pekerjaan.info
    baris = [
        f"# Laporan restorasi: {pekerjaan.sumber.name}",
        "",
        f"- **ID pekerjaan:** `{pekerjaan.id}`",
        f"- **Keadaan:** {s.get('keadaan')}",
        f"- **Sumber:** {info['lebar']}x{info['tinggi']} @ {float(info['fps']):.3f} fps, "
        f"{pekerjaan.total_frame} frame",
        f"- **Keluaran:** {s.get('keluaran', '-')} ({'x'.join(map(str, s.get('ukuran_keluaran', [])))})",
        f"- **Preset:** {pekerjaan.nama_preset}  |  **Branding:** {(pekerjaan.branding or {}).get('nama', '-')}",
        f"- **Area film diwarnai:** {s.get('wilayah')}",
        f"- **Segmen selesai:** {len(s.get('segmen_selesai', []))}/{s.get('jumlah_segmen', '?')}",
        "",
        "## Sesi",
        "",
        "| Mulai | Selesai/berhenti | Durasi | Mesin warna | ffmpeg | Thread | Jeda | Kondisi CPU | Catatan |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in s.get("riwayat", []):
        p = r.get("penjaga", {})
        dur = f"{r['durasi_detik'] / 60:.1f} mnt" if r.get("durasi_detik") else "-"
        suhu = f"{p.get('suhu_cpu_min_c', '?')}-{p.get('suhu_cpu_maks_c', '?')} °C"
        if p.get("performa_cpu_min_persen") is not None:
            suhu += f", performa min {p['performa_cpu_min_persen']}%"
        mesin = r.get("mesin_onnx")
        if r.get("pindah_ke_cpu"):
            mesin = f"{mesin} → cpu (GPU hang {r.get('galat_gpu', 0)}x)"
        elif r.get("galat_gpu"):
            mesin = f"{mesin} (pulih dari GPU hang {r['galat_gpu']}x)"
        catatan = " ".join(str(r.get("alasan", "")).split()).replace("|", "/")
        if len(catatan) > 160:
            catatan = catatan[:80] + " … " + catatan[-70:]
        baris.append(f"| {r.get('mulai')} | {r.get('selesai') or r.get('berhenti', '-')} | {dur} | "
                     f"{mesin} | {r.get('mode_ffmpeg')} | {r.get('thread')} | "
                     f"{p.get('jumlah_jeda', 0)}x / {p.get('total_jeda_menit', 0)} mnt | {suhu} | {catatan} |")
    baris += ["", "## Pengaturan preset", "", "```json",
              json.dumps(pekerjaan.preset, indent=2, ensure_ascii=False), "```",
              "", f"_Dibuat {datetime.now().isoformat(timespec='seconds')} oleh Restore Studio._", ""]
    path = dasar.with_suffix(".md")
    path.write_text("\n".join(baris), encoding="utf-8")
    return str(path)
