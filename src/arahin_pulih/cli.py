"""Perintah terminal Arahin Pulih.

Contoh:
  python -m arahin_pulih jalankan "video.mp4"
  python -m arahin_pulih jalankan "video.mp4" --branding imp --mesin directml --ffmpeg gpu
  python -m arahin_pulih jalankan "video.mp4" --mulai 30 --durasi 10      (tes 10 detik)
  python -m arahin_pulih cek
  python -m arahin_pulih benchmark "video.mp4"
  python -m arahin_pulih pekerjaan
Menjalankan perintah 'jalankan' yang sama lagi = melanjutkan pekerjaan yang terhenti.
"""
import argparse
import json
import sys

from . import __version__, jalur, konfigurasi, model


def _branding_dari_args(a) -> dict | None:
    b = konfigurasi.branding(a.branding) if a.branding else None
    if a.judul or a.credit:
        b = dict(b or {"nama": "kustom"})
        if a.judul:
            b["judul"] = a.judul
        if a.credit:
            b["credit"] = a.credit
    return b


def cmd_jalankan(a):
    from .pipeline import Pekerjaan
    if a.mesin == "kaggle":
        from .kaggle import klien
        return klien.jalankan_dari_cli(a)
    aturan = konfigurasi.batas_aman()
    tanya = (lambda pesan: (print(pesan + " -> disetujui lewat --ya"), True)[1]) if a.ya else model.tanya_terminal
    preset = konfigurasi.preset(a.preset)
    if a.potong:   # masuk ke preset -> ikut menentukan id pekerjaan (hasil berbeda = pekerjaan berbeda)
        preset.setdefault("skala", {})["potong"] = "area_film"
    pk = Pekerjaan(a.video, preset, a.preset, _branding_dari_args(a), aturan,
                   mesin_onnx=a.mesin, mode_ffmpeg=a.ffmpeg, diam=a.diam, mulai=a.mulai, durasi=a.durasi,
                   keluaran=a.keluaran, lokal=not a.cloud, tanya=tanya,
                   perintah=sys.argv[1:])
    try:
        pk.jalankan()
    except KeyboardInterrupt:
        print("\nDihentikan. Jalankan perintah yang sama lagi untuk melanjutkan dari segmen terakhir.")
        sys.exit(130)


def cmd_cek(a):
    from .mesin import ffmpeg as ff, onnx
    from .penjaga import sensor
    print(f"Arahin Pulih {__version__}")
    print(f"Root proyek : {jalur.ROOT}")
    print(f"Folder media: {jalur.MEDIA}")
    try:
        ff.perlu_ffmpeg()
        print("ffmpeg      : ada, encoder:", ", ".join(sorted(ff.encoder_tersedia())) or "-")
    except RuntimeError as e:
        print("ffmpeg      :", e)
    try:
        print("Mesin ONNX  :", ", ".join(onnx.tersedia()))
    except Exception as e:
        print("Mesin ONNX  : onnxruntime tidak bisa dimuat:", e)
    for nama, m in model.DAFTAR.items():
        print(f"Model {nama:<6}: {'siap' if model.siap(nama) else 'BELUM ADA'} ({m.path})")
    r = sensor.ringkasan()
    print(f"Suhu CPU    : {r['suhu_cpu_c'] if r['suhu_cpu_c'] is not None else 'tidak terbaca'} °C")
    print(f"Charger     : {'tersambung' if r['dicas'] else 'baterai' if r['dicas'] is False else 'tidak ada baterai'}"
          f" ({r['baterai_persen']}%)")
    print(f"Beban CPU   : {r['beban_cpu_persen']}% dari {r['jumlah_thread']} thread")
    token = konfigurasi.ada_rahasia("KAGGLE_API_TOKEN") or konfigurasi.ada_rahasia("KAGGLE_KEY")
    print(f"Kaggle      : username {'ada' if konfigurasi.ada_rahasia('KAGGLE_USERNAME') else 'belum diisi'}, "
          f"token {'ada' if token else 'belum diisi'} (di .env; nilainya tidak ditampilkan)")
    print(f"Benchmark   : {'ada' if jalur.BENCHMARK_LOKAL.exists() else 'belum (jalankan: benchmark <video>)'}")


def cmd_benchmark(a):
    from . import benchmark
    aturan = konfigurasi.batas_aman()
    benchmark.jalankan(a.video, int(aturan.get("maks_thread", 6)))


def cmd_pekerjaan(a):
    if not jalur.KERJA.exists():
        print("Belum ada pekerjaan.")
        return
    for st in sorted(jalur.KERJA.glob("*/status.json")):
        s = json.loads(st.read_text(encoding="utf-8"))
        prog = s.get("progres") or {}
        print(f"{s.get('id')}  {s.get('keadaan', '?'):<9} {len(s.get('segmen_selesai', []))}/{s.get('jumlah_segmen', '?')} segmen"
              f"  {prog.get('persen', '')}{'%' if prog else ''}  {s.get('sumber')}")


def cmd_preset(a):
    print("Preset  :", ", ".join(konfigurasi.daftar_nama(jalur.PRESET)))
    print("Branding:", ", ".join(konfigurasi.daftar_nama(jalur.BRANDING)))


def cmd_gui(a):
    from .gui import jendela
    jendela.buka("server" if a.server_saja else "browser" if a.browser else "jendela", a.port)


def buat_parser():
    ap = argparse.ArgumentParser(prog="arahin-pulih", description="Restorasi video lama: lokal (CPU/GPU) atau Kaggle.")
    sub = ap.add_subparsers(dest="perintah", required=True)

    j = sub.add_parser("jalankan", help="restorasi satu video (atau lanjutkan yang terhenti)")
    j.add_argument("video")
    j.add_argument("--preset", default="standar")
    j.add_argument("--branding", help="profil judul dari folder branding/, mis. imp")
    j.add_argument("--judul", help="judul kustom (menimpa branding)")
    j.add_argument("--credit", help="credit kustom (menimpa branding)")
    j.add_argument("--mesin", default="auto", choices=["auto", "cpu", "directml", "cuda", "kaggle"],
                   help="mesin model warna (kaggle = kirim ke GPU T4 Kaggle)")
    j.add_argument("--ffmpeg", default="auto", choices=["auto", "cpu", "gpu"], help="mode ffmpeg")
    j.add_argument("--diam", action="store_true", help="mode diam: 2 thread, prioritas sangat rendah")
    j.add_argument("--potong", action="store_true",
                   help="buang bar hitam: crop ke area film yang terdeteksi, lalu upscale (jangan dipakai kalau caption ada di bar)")
    j.add_argument("--mulai", type=float, help="(tes) mulai detik ke-")
    j.add_argument("--durasi", type=float, help="(tes) proses N detik saja")
    j.add_argument("--keluaran", help="path file hasil (default: media/hasil/)")
    j.add_argument("--ya", action="store_true",
                   help="setujui tanpa ditanya (kaggle: upload + kuota + hapus setelah diunduh; lokal: download model)")
    j.add_argument("--siapkan-saja", action="store_true", help="(kaggle) siapkan paket saja, tanpa upload")
    j.add_argument("--cloud", action="store_true", help=argparse.SUPPRESS)  # dipakai skrip di Kaggle
    j.set_defaults(fn=cmd_jalankan)

    sub.add_parser("cek", help="cek ffmpeg, mesin GPU, model, sensor, .env").set_defaults(fn=cmd_cek)
    b = sub.add_parser("benchmark", help="ukur kecepatan CPU vs GPU di mesin ini")
    b.add_argument("video")
    b.set_defaults(fn=cmd_benchmark)
    sub.add_parser("pekerjaan", help="daftar pekerjaan dan statusnya").set_defaults(fn=cmd_pekerjaan)
    sub.add_parser("preset", help="daftar preset dan branding").set_defaults(fn=cmd_preset)
    g = sub.add_parser("gui", help="buka tampilan Arahin Pulih (jendela desktop atau browser)")
    g.add_argument("--browser", action="store_true", help="buka di browser, bukan jendela desktop")
    g.add_argument("--server-saja", action="store_true", help="jalankan server tanpa membuka jendela")
    g.add_argument("--port", type=int, help="port lokal (default: 8765 atau berikutnya yang kosong)")
    g.set_defaults(fn=cmd_gui)

    from .kaggle import cli as kcli
    kcli.daftarkan(sub)
    return ap


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    a = buat_parser().parse_args(argv)
    try:
        a.fn(a)
    except konfigurasi.KesalahanKonfigurasi as e:
        sys.exit(f"Kesalahan pengaturan: {e}")
