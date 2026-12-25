"""Deteksi area film di dalam frame (abaikan bar hitam dan caption yang ada di bar)."""
import cv2
import numpy as np


def deteksi(path, w: int, h: int, sampel: int = 24) -> tuple[int, int, int, int]:
    """Kembalikan (x, y, lebar, tinggi) area film. Full frame kalau tidak ada bar hitam.

    Cara kerja: proyeksi maksimum dari beberapa frame. Bar hitam = gelap di SEMUA frame sampel.
    Caption di bar biasanya di tengah, sedangkan film mengisi sampai tepi kiri/kanan.
    Teruji: Batavia (774x576, full frame) dan Singaraja (478x850, film 476x348 di y=250).
    """
    cap = cv2.VideoCapture(str(path))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
    acc = None
    for k in range(sampel):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(n * (k + 0.5) / sampel))
        ok, f = cap.read()
        if not ok:
            continue
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        acc = g if acc is None else np.maximum(acc, g)
    cap.release()
    if acc is None:
        return 0, 0, w, h

    lit = acc > 20
    tepi = max(4, w // 8)
    kiri, kanan, tengah = lit[:, :tepi].mean(1), lit[:, -tepi:].mean(1), lit.mean(1)
    y0, y1 = _jalur_terpanjang(((kiri > 0.3) | (kanan > 0.3)) & (tengah > 0.3))
    if y1 - y0 < h * 0.2:
        return 0, 0, w, h
    x0, x1 = _jalur_terpanjang(lit[y0:y1].mean(0) > 0.1)
    if x1 - x0 < w * 0.2:
        x0, x1 = 0, w
    x0, y0 = x0 // 2 * 2, y0 // 2 * 2
    rw, rh = (x1 - x0) // 2 * 2, (y1 - y0) // 2 * 2
    if rw >= w * 0.97 and rh >= h * 0.97:
        return 0, 0, w, h
    return x0, y0, rw, rh


def _jalur_terpanjang(mask) -> tuple[int, int]:
    terbaik, mulai = (0, 0), None
    for i, v in enumerate(list(mask) + [False]):
        if v and mulai is None:
            mulai = i
        elif not v and mulai is not None:
            if i - mulai > terbaik[1] - terbaik[0]:
                terbaik = (mulai, i)
            mulai = None
    return terbaik
