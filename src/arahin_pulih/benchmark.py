"""Benchmark di mesin ini: model warna (cpu vs directml/cuda) dan ffmpeg (cpu vs gpu).

Hasil disimpan ke pengaturan/benchmark-lokal.json, lalu dipakai pilihan 'auto'.
Angka diukur, bukan ditebak. Jalankan saat laptop tidak sedang render lain supaya adil.
"""
import json
import subprocess
import time
from datetime import datetime

import numpy as np

from . import jalur, model
from .mesin import ffmpeg as ff, onnx
from .penjaga import sensor


def _ukur_onnx(mesin, thread, ulang=12):
    """Kembalikan (detik_per_keyframe, stabil). Tidak stabil = GPU sempat hang / jatuh ke CPU."""
    import cv2
    from .langkah.warna import Pewarna
    p = Pewarna(model.DAFTAR["ddcolor"].path, mesin, thread, {"ukuran": 256}, (0, 0, 640, 480), (640, 480),
                log=lambda *a: None)
    g = (np.random.default_rng(0).random((480, 640)) * 255).astype(np.uint8)
    g = cv2.GaussianBlur(g, (0, 0), 3)
    p._ab_model(g)  # pemanasan (DirectML mengompilasi shader di run pertama)
    t = time.perf_counter()
    for _ in range(ulang):
        p._ab_model(g)
    return (time.perf_counter() - t) / ulang, (p.galat_gpu == 0 and not p.pindah_ke_cpu)


def _ambil_frame(src, n, info):
    w, h = info["lebar"], info["tinggi"]
    cmd = ff.perintah_baca(src, 0, n, {"kekuatan": "mati", "deflicker": False}, "cpu", 4)
    out = subprocess.run(cmd, capture_output=True).stdout
    k = len(out) // (w * h)
    return [np.frombuffer(out[i * w * h:(i + 1) * w * h], np.uint8).reshape(h, w) for i in range(k)]


def _ukur_baca(src, n, mode, thread):
    cmd = ff.perintah_baca(src, 0, n, {"kekuatan": "sedang", "deflicker": True}, mode, thread)
    t = time.perf_counter()
    r = subprocess.run(cmd, capture_output=True)
    dt = time.perf_counter() - t
    if r.returncode != 0:
        return None, r.stderr.decode(errors="ignore")[-300:]
    return n / dt, None


def _ukur_tulis(frames, info, mode, thread, enc, folder):
    w, h = info["lebar"], info["tinggi"]
    dst = folder / f"bench_{mode}.mp4"
    cmd = ff.perintah_tulis(dst.name, w, h, info["fps_teks"], {"sisi_pendek": 1080, "sharpen": 0.35},
                            {"crf": 16, "preset": "medium"}, [], mode, thread, enc)
    t = time.perf_counter()
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, cwd=str(folder), stderr=subprocess.PIPE)
    try:
        for g in frames:
            p.stdin.write(np.repeat(g[:, :, None], 3, axis=2).tobytes())
        p.stdin.close()
    except BrokenPipeError:
        pass
    err = p.stderr.read().decode(errors="ignore")
    p.wait()
    dt = time.perf_counter() - t
    dst.unlink(missing_ok=True)
    if p.returncode != 0:
        return None, err[-300:]
    return len(frames) / dt, None


def jalankan(video, thread: int, log=print) -> dict:
    ff.perlu_ffmpeg()
    hasil = {"waktu": datetime.now().isoformat(timespec="seconds"), "video_uji": str(video),
             "kondisi_awal": sensor.ringkasan(), "thread": thread, "onnx_detik_per_keyframe": {},
             "ffmpeg_fps": {}, "galat": {}}
    if sensor.ringkasan()["beban_cpu_persen"] > 40:
        log("PERINGATAN: CPU sedang sibuk (>40%). Hasil benchmark bisa tidak akurat.")

    if model.siap("ddcolor"):
        for m in onnx.tersedia():
            log(f"- model warna DDColor @256 di {m} ...")
            try:
                dt, stabil = _ukur_onnx(m, thread)
                hasil["onnx_detik_per_keyframe"][m] = round(dt, 3)
                hasil.setdefault("onnx_stabil", {})[m] = stabil
                log(f"    {dt:.3f} detik/keyframe{'' if stabil else '  (TIDAK STABIL: GPU sempat hang)'}")
            except Exception as e:
                hasil["galat"][f"onnx_{m}"] = str(e)[:300]
                log(f"    gagal: {e}")
    else:
        log("- model DDColor belum ada, benchmark warna dilewati")

    info = ff.probe(video)
    n = int(min(150, info["frame"]))
    enc = ff.encoder_tersedia()
    folder = jalur.KERJA / "_benchmark"
    folder.mkdir(parents=True, exist_ok=True)
    frames = _ambil_frame(video, n, info)
    for mode in ("cpu", "gpu"):
        log(f"- ffmpeg {mode}: denoise ...")
        fps, err = _ukur_baca(video, n, mode, thread)
        hasil["ffmpeg_fps"][f"denoise_{mode}"] = round(fps, 2) if fps else None
        if err:
            hasil["galat"][f"denoise_{mode}"] = err
        log(f"    {fps:.2f} fps" if fps else f"    gagal: {err}")
        log(f"- ffmpeg {mode}: upscale + encode ...")
        fps, err = _ukur_tulis(frames, info, mode, thread, enc, folder)
        hasil["ffmpeg_fps"][f"encode_{mode}"] = round(fps, 2) if fps else None
        if err:
            hasil["galat"][f"encode_{mode}"] = err
        log(f"    {fps:.2f} fps" if fps else f"    gagal: {err}")

    rek = {}
    o = hasil["onnx_detik_per_keyframe"]
    stabil = {m: d for m, d in o.items() if hasil.get("onnx_stabil", {}).get(m, False)}
    rek["onnx"] = min(stabil, key=stabil.get) if stabil else "cpu"
    f = hasil["ffmpeg_fps"]

    def waktu(mode):
        a, b = f.get(f"denoise_{mode}"), f.get(f"encode_{mode}")
        return (1 / a + 1 / b) if a and b else None
    tc, tg = waktu("cpu"), waktu("gpu")
    rek["ffmpeg"] = "gpu" if (tg and tc and tg < tc * 0.95) else "cpu"
    hasil["rekomendasi"] = rek
    hasil["catatan"] = ("Vega 8 berbagi daya & panas dengan CPU; kombinasi warna=directml + ffmpeg=gpu "
                        "berebut GPU yang sama. Uji juga dengan pekerjaan tes pendek.")
    jalur.BENCHMARK_LOKAL.write_text(json.dumps(hasil, indent=2, ensure_ascii=False), encoding="utf-8")
    log(f"Rekomendasi: warna={rek.get('onnx', '-')}, ffmpeg={rek['ffmpeg']}  -> disimpan ke {jalur.BENCHMARK_LOKAL.name}")
    return hasil
