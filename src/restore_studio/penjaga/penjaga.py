"""Penjaga sumber daya: menjaga laptop tetap aman selama proses berat.

Kebijakan (pengaturan/batas-aman.yaml):
- kerja berat lokal hanya saat dicas (hanya_saat_dicas)
- jeda kalau suhu >= suhu_jeda_c, lanjut kalau <= suhu_lanjut_c (sensor suhu laptop ini hampir statis,
  jadi ini hanya pelengkap)
- indikator UTAMA panas: throttling. Kalau "% Processor Performance" < ambang_throttle_persen sebanyak
  throttle_berturut kali berturut-turut -> istirahat istirahat_throttle_menit menit
- opsional: istirahat terjadwal tiap istirahat_tiap_menit menit
- batasi thread + turunkan prioritas proses
Sensor dibaca di thread latar (typeperf butuh 1-2 detik) supaya tidak memperlambat render.
Proses anak (ffmpeg) di-suspend saat jeda dan di-resume setelahnya -> pekerjaan TIDAK diulang.
"""
import subprocess
import sys
import threading
import time

import psutil

from . import sensor

PRIORITAS_WIN = {
    "normal": getattr(psutil, "NORMAL_PRIORITY_CLASS", 0),
    "rendah": getattr(psutil, "BELOW_NORMAL_PRIORITY_CLASS", 10),
    "sangat_rendah": getattr(psutil, "IDLE_PRIORITY_CLASS", 19),
}
FLAG_PROSES_WIN = {
    "normal": 0,
    "rendah": getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0),
    "sangat_rendah": getattr(subprocess, "IDLE_PRIORITY_CLASS", 0),
}


class Penjaga:
    def __init__(self, aturan: dict, diam: bool = False, log=print, lokal: bool = True):
        self.aturan = dict(aturan)
        if diam:
            self.aturan.update(aturan.get("mode_diam", {}))
        self.log = log
        self.lokal = lokal  # False di Kaggle: batas suhu/charger laptop tidak berlaku di cloud
        self.jeda_total = 0.0
        self.jumlah_jeda = 0
        self.suhu_min = self.suhu_maks = self.performa_min = None
        self._proses = []
        self._kunci = threading.Lock()
        self._nilai = {"dicas": sensor.dicas(), "suhu": None, "performa": None}
        self._throttle_berturut = 0
        self._perlu_istirahat_throttle = False
        self._terakhir_istirahat = time.time()
        self._berhenti = threading.Event()
        self.file_jeda = None        # Path; kalau file ini ada -> jeda manual (dibuat oleh GUI)
        self.saat_jeda = None        # callback(alasan | None): dipanggil saat mulai/selesai jeda
        self.terapkan_prioritas()
        if lokal:
            threading.Thread(target=self._pantau, daemon=True, name="penjaga-sensor").start()

    # ------------------------------------------------------------------ batas
    @property
    def thread(self) -> int:
        total = psutil.cpu_count(logical=True) or 4
        return max(1, min(int(self.aturan.get("maks_thread", total)), total))

    @property
    def flag_proses(self) -> int:
        return FLAG_PROSES_WIN.get(self.aturan.get("prioritas", "rendah"), 0) if sys.platform == "win32" else 0

    def terapkan_prioritas(self):
        try:
            p = psutil.Process()
            if sys.platform == "win32":
                p.nice(PRIORITAS_WIN.get(self.aturan.get("prioritas", "rendah"), PRIORITAS_WIN["rendah"]))
            else:
                p.nice({"normal": 0, "rendah": 10, "sangat_rendah": 19}.get(self.aturan.get("prioritas"), 10))
        except Exception:
            pass

    def daftarkan(self, proc):
        with self._kunci:
            self._proses.append(proc)

    def lepas(self, proc):
        with self._kunci:
            if proc in self._proses:
                self._proses.remove(proc)

    def hentikan(self):
        self._berhenti.set()

    # ------------------------------------------------------------------ thread sensor
    def _pantau(self):
        interval = float(self.aturan.get("interval_cek_detik", 10))
        while not self._berhenti.is_set():
            dicas = sensor.dicas()
            suhu = sensor.suhu_cpu(0)
            perf = sensor.performa_cpu()
            with self._kunci:
                self._nilai = {"dicas": dicas, "suhu": suhu, "performa": perf}
                if suhu is not None:
                    self.suhu_maks = suhu if self.suhu_maks is None else max(self.suhu_maks, suhu)
                    self.suhu_min = suhu if self.suhu_min is None else min(self.suhu_min, suhu)
                # throttling hanya bermakna saat kita sedang bekerja (tidak sedang jeda)
                if perf is not None and not self._sedang_jeda:
                    self.performa_min = perf if self.performa_min is None else min(self.performa_min, perf)
                    if perf < float(self.aturan.get("ambang_throttle_persen", 70)):
                        self._throttle_berturut += 1
                    else:
                        self._throttle_berturut = 0
                    if self._throttle_berturut >= int(self.aturan.get("throttle_berturut", 3)):
                        self._throttle_berturut = 0
                        self._perlu_istirahat_throttle = True
            self._berhenti.wait(interval)

    _sedang_jeda = False

    @property
    def nilai(self) -> dict:
        with self._kunci:
            return dict(self._nilai)

    # ------------------------------------------------------------------ keputusan
    def alasan_jeda(self) -> tuple[str, float] | None:
        """(alasan, lama_istirahat_detik). lama 0 = tunggu sampai kondisi aman."""
        if self.file_jeda is not None and self.file_jeda.exists():
            return "dijeda manual dari GUI", 0
        if not self.lokal:
            return None
        n = self.nilai
        if self.aturan.get("hanya_saat_dicas", True) and n["dicas"] is False:
            return "laptop memakai baterai (kerja berat lokal hanya saat dicas)", 0
        if n["suhu"] is not None and n["suhu"] >= float(self.aturan.get("suhu_jeda_c", 85)):
            return f"suhu CPU {n['suhu']:.0f}°C (batas {self.aturan.get('suhu_jeda_c', 85)}°C)", 0
        with self._kunci:
            throttle, self._perlu_istirahat_throttle = self._perlu_istirahat_throttle, False
        if throttle:
            return (f"CPU throttling (performa {n['performa']}%, tanda kepanasan)",
                    float(self.aturan.get("istirahat_throttle_menit", 3)) * 60)
        tiap = float(self.aturan.get("istirahat_tiap_menit", 0) or 0)
        if tiap > 0 and time.time() - self._terakhir_istirahat > tiap * 60:
            return f"istirahat terjadwal tiap {tiap:.0f} menit", float(self.aturan.get("istirahat_lama_menit", 3)) * 60
        return None

    def _boleh_lanjut(self) -> bool:
        if self.file_jeda is not None and self.file_jeda.exists():
            return False
        if not self.lokal:
            return True
        n = self.nilai
        if n["suhu"] is not None and n["suhu"] > float(self.aturan.get("suhu_lanjut_c", 75)):
            return False
        if self.aturan.get("hanya_saat_dicas", True) and n["dicas"] is False:
            return False
        return True

    def periksa(self, paksa: bool = False):
        """Murah dipanggil tiap frame (hanya membaca nilai sensor terakhir dari thread latar)."""
        hasil = self.alasan_jeda()
        if not hasil:
            return
        alasan, lama = hasil
        self.jumlah_jeda += 1
        mulai = time.time()
        rencana = f"istirahat {lama / 60:.0f} menit" if lama else "menunggu kondisi aman"
        self.log(f"\nJEDA: {alasan}. {rencana[0].upper() + rencana[1:]} (proses tidak diulang)...")
        self._sedang_jeda = True
        if self.saat_jeda:
            self.saat_jeda(alasan)
        self._suspend(True)
        try:
            if lama:
                time.sleep(lama)
            while not self._boleh_lanjut():
                time.sleep(15)
        finally:
            self._suspend(False)
            self._sedang_jeda = False
            if self.saat_jeda:
                self.saat_jeda(None)
        self._terakhir_istirahat = time.time()
        durasi = time.time() - mulai
        self.jeda_total += durasi
        self.log(f"LANJUT setelah jeda {durasi / 60:.1f} menit")

    def _suspend(self, ya: bool):
        with self._kunci:
            daftar = list(self._proses)
        for proc in daftar:
            try:
                ps = psutil.Process(proc.pid)
                ps.suspend() if ya else ps.resume()
            except Exception:
                pass

    def ringkasan(self) -> dict:
        return {
            "jumlah_jeda": self.jumlah_jeda,
            "total_jeda_menit": round(self.jeda_total / 60, 1),
            "suhu_cpu_min_c": self.suhu_min,
            "suhu_cpu_maks_c": self.suhu_maks,
            "performa_cpu_min_persen": self.performa_min,
            "thread": self.thread,
            "prioritas": self.aturan.get("prioritas", "rendah"),
        }
