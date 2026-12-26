"""Pekerjaan restorasi per segmen (bisa dijeda & dilanjut tanpa mengulang).

Satu pekerjaan = satu video sumber + preset + (opsional) branding + mode mesin.
ID pekerjaan dihitung dari isi semua itu, jadi menjalankan perintah yang sama lagi = MELANJUTKAN.

Folder kerja: media/kerja/<nama>-<id>/
  status.json        status, progres, segmen yang selesai (ditulis atomik)
  seg_00000.mp4 ...  segmen video hasil akhir (tanpa audio)
  seg_00000.npz ...  state pewarnaan setelah segmen itu (untuk lanjut tanpa lompatan warna)
"""
import hashlib
import json
import os
import subprocess
import time
from datetime import datetime
from pathlib import Path

import numpy as np

from . import jalur, laporan, model
from .langkah import judul as judul_mod, wilayah
from .langkah.warna import Pewarna
from .mesin import ffmpeg as ff, onnx
from .penjaga import Penjaga, sensor

DETIK_SEGMEN = 10


def _tulis_json(path: Path, data: dict):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    os.replace(tmp, path)


class Pekerjaan:
    def __init__(self, sumber, preset: dict, nama_preset: str, branding: dict | None, aturan: dict,
                 mesin_onnx="auto", mode_ffmpeg="auto", diam=False, mulai=None, durasi=None,
                 keluaran=None, log=print, lokal=True, tanya=model.tanya_terminal, perintah=None):
        ff.perlu_ffmpeg()
        self.sumber = Path(sumber).resolve()
        if not self.sumber.exists():
            raise FileNotFoundError(f"File tidak ada: {self.sumber}")
        self.preset, self.nama_preset, self.branding = preset, nama_preset, branding
        self.log, self.tanya = log, tanya
        self.penjaga = Penjaga(aturan, diam=diam, log=log, lokal=lokal)
        self.mode_ffmpeg = ff.pilih_mode(mode_ffmpeg if mode_ffmpeg != "auto" else aturan.get("ffmpeg_mode", "auto"))
        self.warna_aktif = bool(preset.get("warna", {}).get("aktif", True))
        self.mesin_onnx = onnx.pilih(mesin_onnx if mesin_onnx != "auto" else aturan.get("onnx_mesin", "auto")) \
            if self.warna_aktif else "-"

        self.info = ff.probe(self.sumber)
        fps = self.info["fps"]
        self.frame_awal = int(round((mulai or 0) * fps))
        total = self.info["frame"] - self.frame_awal
        if durasi:
            total = min(total, int(round(durasi * fps)))
        self.total_frame = max(0, total)
        self.mulai, self.durasi = mulai, durasi

        kunci = json.dumps({
            "sumber": str(self.sumber), "ukuran": self.sumber.stat().st_size,
            "mtime": int(self.sumber.stat().st_mtime), "preset": preset, "branding": branding,
            "mulai": mulai, "durasi": durasi, "ffmpeg": self.mode_ffmpeg}, sort_keys=True, default=str)
        self.id = hashlib.sha1(kunci.encode()).hexdigest()[:10]
        jalur.pastikan_folder()
        self.folder = jalur.KERJA / f"{self.sumber.stem}-{self.id}"
        self.folder.mkdir(parents=True, exist_ok=True)
        tag = f" [tes {mulai or 0:g}s]" if (mulai or durasi) else ""
        self.keluaran = Path(keluaran).resolve() if keluaran else jalur.HASIL / f"{self.sumber.stem} - restored{tag}.mp4"
        if self.keluaran == self.sumber:
            raise ValueError("Keluaran tidak boleh menimpa file asli.")
        self.path_status = self.folder / "status.json"
        self.status = self._muat_status()
        self.perintah = perintah
        self.penjaga.file_jeda = self.folder / "jeda.flag"
        self.penjaga.saat_jeda = self._saat_jeda

    # ------------------------------------------------------------------ status
    def _muat_status(self) -> dict:
        if self.path_status.exists():
            s = json.loads(self.path_status.read_text(encoding="utf-8"))
            if s.get("segmen_selesai"):
                self.log(f"Melanjutkan pekerjaan {self.id}: {len(s['segmen_selesai'])} segmen sudah selesai.")
            return s
        return {"id": self.id, "sumber": str(self.sumber), "preset": self.nama_preset,
                "branding": (self.branding or {}).get("nama"), "dibuat": datetime.now().isoformat(timespec="seconds"),
                "segmen_selesai": [], "riwayat": [], "keadaan": "baru"}

    def _simpan_status(self, **ubah):
        self.status.update(ubah)
        _tulis_json(self.path_status, self.status)

    # ------------------------------------------------------------------ jalankan
    def jalankan(self) -> Path:
        w, h = self.info["lebar"], self.info["tinggi"]
        fps = self.info["fps"]
        seg_n = max(1, int(round(float(fps) * DETIK_SEGMEN)))
        jumlah_seg = (self.total_frame + seg_n - 1) // seg_n
        thread = self.penjaga.thread
        t_mulai = time.time()
        sesi = {"mulai": datetime.now().isoformat(timespec="seconds"), "mesin_onnx": self.mesin_onnx,
                "mode_ffmpeg": self.mode_ffmpeg, "thread": thread, "kondisi_awal": sensor.ringkasan()}
        self.status["riwayat"].append(sesi)

        if "wilayah" not in self.status:
            mode_w = self.preset.get("warna", {}).get("wilayah", "auto")
            self.status["wilayah"] = list(wilayah.deteksi(self.sumber, w, h)) if mode_w == "auto" else [0, 0, w, h]
        wil = tuple(self.status["wilayah"])

        self.log(f"Sumber   : {self.sumber.name}  {w}x{h} @ {float(fps):.3f} fps, {self.total_frame} frame, "
                 f"{jumlah_seg} segmen x {DETIK_SEGMEN} dtk")
        self.log(f"Preset   : {self.nama_preset}   Branding: {(self.branding or {}).get('nama', '-')}")
        self.log(f"Mesin    : warna={self.mesin_onnx}  ffmpeg={self.mode_ffmpeg}  thread={thread}  "
                 f"prioritas={self.penjaga.aturan.get('prioritas')}")
        skala = self.preset.get("skala", {})
        potong = skala.get("potong") == "area_film" and wil != (0, 0, w, h)
        cx, cy, cw, ch = wil if potong else (0, 0, w, h)
        if potong:
            self.log(f"Crop     : bar hitam dibuang, gambar {cw}x{ch} dari ({cx},{cy})")
        elif wil != (0, 0, w, h):
            self.log(f"Area film: {wil[2]}x{wil[3]} di ({wil[0]},{wil[1]}) - di luar area tetap hitam-putih")

        pewarna = None
        if self.warna_aktif:
            path_model = model.pastikan("ddcolor", tanya=self.tanya)
            pewarna = Pewarna(path_model, self.mesin_onnx, thread, self.preset.get("warna", {}), wil, (w, h), log=self.log)

        ow, oh = ff.ukuran_keluaran(cw, ch, int(skala.get("sisi_pendek", 1080)))
        enc_ada = ff.encoder_tersedia()
        film_bawah = 1.0 if potong else (wil[1] + wil[3]) / h
        self._simpan_status(keadaan="berjalan", pid=os.getpid(), perintah=self.perintah, cwd=os.getcwd(), jeda=None,
                            nama_sumber=self.sumber.name, lebar=w, tinggi=h, fps=float(fps),
                            frame_awal=self.frame_awal, frame_per_segmen=seg_n,
                            total_frame=self.total_frame, jumlah_segmen=jumlah_seg,
                            ukuran_keluaran=[ow, oh], keluaran=str(self.keluaran))

        frame_selesai = sum(min(seg_n, self.total_frame - k * seg_n) for k in self.status["segmen_selesai"])
        frame_sesi = 0
        t_sesi = time.time()
        terakhir_lapor = 0.0
        try:
            for k in range(jumlah_seg):
                if k in self.status["segmen_selesai"]:
                    continue
                if pewarna is not None and k > 0:
                    pewarna.muat_state(self.folder / f"seg_{k - 1:05d}.npz")
                self.penjaga.periksa(paksa=True)

                n = min(seg_n, self.total_frame - k * seg_n)
                f0 = self.frame_awal + k * seg_n
                t0 = float(f0 / fps)
                offset_judul = float((k * seg_n) / fps)
                dst = self.folder / f"seg_{k:05d}.mp4"
                tmp = self.folder / f"seg_{k:05d}.part.mp4"

                cmd_baca = ff.perintah_baca(self.sumber, t0, n, self.preset.get("denoise", {}), self.mode_ffmpeg, thread)
                f_judul = judul_mod.filter_judul(self.branding, self.folder, ow, oh, film_bawah, offset_judul)
                cmd_tulis = ff.perintah_tulis(tmp.name, cw, ch, self.info["fps_teks"], skala,
                                              self.preset.get("encode", {}), f_judul, self.mode_ffmpeg, thread, enc_ada)
                flag = self.penjaga.flag_proses
                baca = subprocess.Popen(cmd_baca, stdout=subprocess.PIPE, bufsize=w * h * 4, creationflags=flag)
                tulis = subprocess.Popen(cmd_tulis, stdin=subprocess.PIPE, cwd=str(self.folder), creationflags=flag)
                self.penjaga.daftarkan(baca)
                self.penjaga.daftarkan(tulis)
                dibaca = 0
                try:
                    for _ in range(n):
                        buf = baca.stdout.read(w * h)
                        if len(buf) < w * h:
                            break
                        g = np.frombuffer(buf, np.uint8).reshape(h, w)
                        bgr = pewarna.warnai(g) if pewarna else np.repeat(g[:, :, None], 3, axis=2)
                        if potong:
                            bgr = np.ascontiguousarray(bgr[cy:cy + ch, cx:cx + cw])
                        tulis.stdin.write(bgr.tobytes())
                        dibaca += 1
                        frame_sesi += 1   # total frame yang diproses di sesi ini (untuk fps/ETA)
                        self.penjaga.periksa()
                        now = time.time()
                        if now - terakhir_lapor > 5:
                            terakhir_lapor = now
                            self._lapor_progres(frame_selesai + dibaca, frame_sesi, t_sesi, k, jumlah_seg)
                finally:
                    try:
                        tulis.stdin.close()
                    except Exception:
                        pass
                    tulis.wait()
                    baca.kill()
                    baca.wait()
                    self.penjaga.lepas(baca)
                    self.penjaga.lepas(tulis)
                if tulis.returncode != 0:
                    raise RuntimeError(f"Encode segmen {k} gagal (kode {tulis.returncode}).")
                if dibaca < n:
                    if k < jumlah_seg - 1:
                        raise RuntimeError(f"Segmen {k}: hanya {dibaca}/{n} frame terbaca dari sumber.")
                    self.log(f"  (segmen terakhir: {dibaca}/{n} frame, sumber berakhir lebih awal)")
                os.replace(tmp, dst)
                if pewarna is not None:
                    pewarna.simpan_state(self.folder / f"seg_{k:05d}.npz")
                frame_selesai += dibaca
                self.status["segmen_selesai"].append(k)
                self._simpan_status()

            self.log("Menyambung segmen + audio asli...")
            segmen = [self.folder / f"seg_{k:05d}.mp4" for k in range(jumlah_seg)]
            self.keluaran.parent.mkdir(parents=True, exist_ok=True)
            self._gabung(segmen)
            durasi = time.time() - t_mulai
            sesi.update(selesai=datetime.now().isoformat(timespec="seconds"), durasi_detik=round(durasi),
                        penjaga=self.penjaga.ringkasan(),
                        inferensi_ai=pewarna.jumlah_inferensi if pewarna else 0,
                        galat_gpu=pewarna.galat_gpu if pewarna else 0,
                        pindah_ke_cpu=pewarna.pindah_ke_cpu if pewarna else False)
            self._simpan_status(keadaan="selesai", progres=None)
            path_lap = laporan.tulis(self)
            self.log(f"SELESAI dalam {durasi / 60:.1f} menit -> {self.keluaran}")
            self.log(f"Laporan  : {path_lap}")
            return self.keluaran
        except BaseException as e:
            sesi.update(berhenti=datetime.now().isoformat(timespec="seconds"),
                        alasan=f"{type(e).__name__}: {e}", penjaga=self.penjaga.ringkasan())
            self._simpan_status(keadaan="terhenti" if isinstance(e, KeyboardInterrupt) else "gagal")
            laporan.tulis(self)
            raise

    def _gabung(self, segmen):
        if self.mulai or self.durasi:
            # mode tes: potong audio sesuai rentang
            daftar = self.folder / "daftar-segmen.txt"
            daftar.write_text("".join(f"file '{p.name}'\n" for p in segmen), encoding="utf-8")
            cmd = ["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "concat", "-safe", "0", "-i", daftar.name]
            if self.info["ada_audio"]:
                cmd += ["-ss", f"{float(self.frame_awal / self.info['fps']):.6f}",
                        "-t", f"{float(self.total_frame / self.info['fps']):.6f}", "-i", str(self.sumber),
                        "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k", "-shortest"]
            cmd += ["-c:v", "copy", "-movflags", "+faststart", str(self.keluaran)]
            subprocess.check_call(cmd, cwd=str(self.folder))
        else:
            ff.gabung(segmen, self.sumber, self.keluaran, self.info["ada_audio"], self.folder)

    def _saat_jeda(self, alasan):
        jeda = {"alasan": alasan, "sejak": datetime.now().isoformat(timespec="seconds")} if alasan else None
        self._simpan_status(jeda=jeda)

    def _lapor_progres(self, selesai, frame_sesi, t_sesi, k, jumlah_seg):
        dt = max(time.time() - t_sesi - self.penjaga.jeda_total, 1e-6)   # waktu jeda tidak dihitung
        fps = frame_sesi / dt
        sisa = self.total_frame - selesai
        eta = sisa / fps if fps > 0 else None
        suhu = sensor.suhu_cpu()
        prog = {"frame": selesai, "total": self.total_frame, "persen": round(100 * selesai / max(1, self.total_frame), 1),
                "fps": round(fps, 2), "eta_detik": round(eta) if eta else None, "segmen": k, "jumlah_segmen": jumlah_seg,
                "suhu_cpu_c": suhu, "performa_cpu_persen": self.penjaga.nilai.get("performa"),
                "dicas": self.penjaga.nilai.get("dicas"), "diperbarui": datetime.now().isoformat(timespec="seconds")}
        self._simpan_status(progres=prog)
        eta_t = time.strftime("%H:%M:%S", time.gmtime(eta)) if eta else "?"
        print(f"\r  {prog['persen']:5.1f}%  frame {selesai}/{self.total_frame}  {fps:.2f} fps  ETA {eta_t}  "
              f"suhu {suhu if suhu is not None else '?'}°C   ", end="", flush=True)
