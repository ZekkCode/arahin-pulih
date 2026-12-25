"""Subperintah 'kaggle': status, ambil, kuota, bersihkan."""
import json


def daftarkan(sub):
    k = sub.add_parser("kaggle", help="pekerjaan di GPU T4 Kaggle: status, ambil hasil, kuota, bersihkan")
    ks = k.add_subparsers(dest="aksi", required=True)
    ks.add_parser("status", help="status semua pekerjaan Kaggle").set_defaults(fn=_status)
    a = ks.add_parser("ambil", help="unduh hasil yang sudah selesai (lalu hapus salinan di Kaggle)")
    a.add_argument("--id", help="hanya pekerjaan ini")
    a.set_defaults(fn=_ambil)
    ks.add_parser("kuota", help="sisa kuota GPU Kaggle minggu ini").set_defaults(fn=_kuota)
    b = ks.add_parser("bersihkan", help="hapus dataset + notebook satu pekerjaan di Kaggle")
    b.add_argument("--id", required=True)
    b.set_defaults(fn=_bersihkan)


def _status(a):
    from . import klien
    klien.username()
    klien.status()


def _ambil(a):
    from . import klien
    klien.username()
    klien.ambil(a.id)


def _kuota(a):
    from . import klien
    klien.username()
    print(klien.kuota())


def _bersihkan(a):
    from . import klien
    klien.username()
    for p in klien._semua():
        s = json.loads(p.read_text(encoding="utf-8"))
        if s["id"] == a.id:
            if klien._tanya(f"Hapus {s['dataset']} dan {s['kernel']} dari Kaggle? (salinan lokal tidak disentuh)"):
                klien.bersihkan_kaggle(s)
            return
    print("ID tidak ditemukan. Lihat: kaggle status")
