"""Pewarnaan AI (DDColor ONNX) dengan propagasi optical flow.

Cara kerja (terbukti di video Batavia & Singaraja):
- AI hanya menghitung warna di "keyframe" (tiap N frame, dan di setiap pergantian adegan)
- frame di antaranya: warna keyframe digeser mengikuti gerakan (Farneback optical flow)
- keyframe baru di-blend dengan warna lama yang sudah digeser -> tidak berkedip
- luma (detail) selalu dari frame asli; hanya warna (ab) yang dari model, di resolusi kecil
State disimpan per segmen supaya pekerjaan bisa dijeda/dilanjut tanpa lompatan warna.
"""
from pathlib import Path

import cv2
import numpy as np

from ..mesin import onnx


class Pewarna:
    def __init__(self, model_path, mesin: str, thread: int, opsi: dict, wilayah, ukuran_frame, log=print):
        self.model_path, self.thread, self.log = model_path, thread, log
        self.sesi = onnx.sesi(model_path, mesin, thread)
        self.mesin = mesin
        self.galat_gpu = 0          # berapa kali GPU hang (dicatat di laporan)
        self.pindah_ke_cpu = False
        self.inp = self.sesi.get_inputs()[0].name
        s = int(opsi.get("ukuran", 256))
        self.size = (s, s)
        self.tiap = max(1, int(opsi.get("tiap_frame", 8)))
        self.alpha = 1.0 - float(opsi.get("smoothing", 0.5))
        self.saturasi = float(opsi.get("saturasi", 1.0))
        self.batas_chroma = float(opsi.get("batas_chroma", 45))
        self.lindungi_putih = bool(opsi.get("lindungi_putih", True))
        self.ambang_adegan = float(opsi.get("ambang_adegan", 22))
        self.rx, self.ry, self.rw, self.rh = wilayah
        self.w, self.h = ukuran_frame
        gx, gy = np.meshgrid(np.arange(s, dtype=np.float32), np.arange(s, dtype=np.float32))
        self.gx, self.gy = gx, gy
        # state (disimpan/dimuat per segmen)
        self.prev_small = None
        self.key_ab = None
        self.key_m = None
        self.sejak_key = 10 ** 9
        self.jumlah_inferensi = 0

    # ------------------------------------------------------------------ state
    def simpan_state(self, path: Path):
        if self.key_ab is None:
            return
        np.savez_compressed(path, prev_small=self.prev_small, key_ab=self.key_ab, key_m=self.key_m,
                            sejak_key=np.array([self.sejak_key]))

    def muat_state(self, path: Path):
        if not path.exists():
            return
        d = np.load(path)
        self.prev_small, self.key_ab, self.key_m = d["prev_small"], d["key_ab"], d["key_m"]
        self.sejak_key = int(d["sejak_key"][0])

    # ------------------------------------------------------------------ inti
    def _ab_model(self, gray):
        small = cv2.resize(gray, self.size, interpolation=cv2.INTER_AREA)
        rgb = np.repeat(small[:, :, None], 3, axis=2).astype(np.float32) / 255.0
        L = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)[:, :, :1]
        lab = np.concatenate([L, np.zeros_like(L), np.zeros_like(L)], axis=-1)
        x = cv2.cvtColor(lab, cv2.COLOR_LAB2RGB).transpose(2, 0, 1)[None].astype(np.float32)
        self.jumlah_inferensi += 1
        try:
            y = self.sesi.run(None, {self.inp: x})
        except Exception as e:
            if self.mesin == "cpu":
                raise
            # GPU hang (mis. 887A0006 / TDR Windows: satu perintah GPU > ~2 detik saat GPU juga dipakai
            # aplikasi lain). Sesi GPU yang hang tidak bisa dipakai lagi -> buat ulang sekali, lalu CPU.
            self.galat_gpu += 1
            if self.galat_gpu <= 2:
                self.log(f"\nGPU ({self.mesin}) tidak merespons ({str(e)[-90:].strip()}). Membuat ulang sesi GPU...")
                self.sesi = onnx.sesi(self.model_path, self.mesin, self.thread)
            else:
                self.log(f"\nGPU ({self.mesin}) gagal {self.galat_gpu}x. Pindah ke CPU untuk sisa pekerjaan ini.")
                self.sesi = onnx.sesi(self.model_path, "cpu", self.thread)
                self.mesin, self.pindah_ke_cpu = "cpu", True
            if self.sesi.get_providers()[0] == "CPUExecutionProvider" and self.mesin != "cpu":
                # onnxruntime diam-diam jatuh ke CPU saat GPU tidak bisa dipakai -> catat dengan jujur
                self.log(f"GPU tidak bisa dipakai lagi di proses ini. Lanjut di CPU.")
                self.mesin, self.pindah_ke_cpu = "cpu", True
            self.inp = self.sesi.get_inputs()[0].name
            y = self.sesi.run(None, {self.inp: x})
        return y[0][0].transpose(1, 2, 0).astype(np.float32)

    def _geser(self, ab_src, cur_m, src_m):
        flow = cv2.calcOpticalFlowFarneback(cur_m, src_m, None, 0.5, 3, 21, 3, 5, 1.1, 0)
        return cv2.remap(ab_src, self.gx + flow[..., 0], self.gy + flow[..., 1],
                         interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    def warnai(self, full_gray: np.ndarray) -> np.ndarray:
        """gray uint8 (h, w) -> BGR uint8 (h, w, 3). Di luar area film tetap hitam-putih."""
        g = full_gray[self.ry:self.ry + self.rh, self.rx:self.rx + self.rw]
        small = cv2.resize(g, (64, 48), interpolation=cv2.INTER_AREA).astype(np.float32)
        potong = self.prev_small is None or float(np.mean(np.abs(small - self.prev_small))) > self.ambang_adegan
        self.prev_small = small
        cur_m = cv2.resize(g, self.size, interpolation=cv2.INTER_AREA)

        if potong or self.sejak_key >= self.tiap or self.key_ab is None:
            ab_baru = self._ab_model(g)
            if potong or self.key_ab is None:
                self.key_ab = ab_baru
            else:
                self.key_ab = self.alpha * ab_baru + (1 - self.alpha) * self._geser(self.key_ab, cur_m, self.key_m)
            self.key_m = cur_m
            ab_m = self.key_ab
            self.sejak_key = 0
        else:
            ab_m = self._geser(self.key_ab, cur_m, self.key_m)
        self.sejak_key += 1

        f = g.astype(np.float32) / 255.0
        L = cv2.cvtColor(np.repeat(f[:, :, None], 3, axis=2), cv2.COLOR_RGB2LAB)[:, :, 0]
        ab = cv2.resize(ab_m, (self.rw, self.rh), interpolation=cv2.INTER_CUBIC) * self.saturasi
        if self.batas_chroma > 0:
            mag = np.sqrt(ab[..., 0] ** 2 + ab[..., 1] ** 2) + 1e-6
            ab *= (self.batas_chroma * np.tanh(mag / self.batas_chroma) / mag)[:, :, None]
        if self.lindungi_putih:
            k = np.clip((L - 88.0) / 8.0, 0.0, 1.0)[:, :, None]
            ab *= (1.0 - 0.85 * k)
        bgr = cv2.cvtColor(np.dstack([L, ab]).astype(np.float32), cv2.COLOR_LAB2BGR)
        bgr = np.clip(bgr * 255.0 + 0.5, 0, 255).astype(np.uint8)
        if (self.rw, self.rh) != (self.w, self.h):
            kanvas = cv2.cvtColor(full_gray, cv2.COLOR_GRAY2BGR)
            kanvas[self.ry:self.ry + self.rh, self.rx:self.rx + self.rw] = bgr
            return kanvas
        return bgr
