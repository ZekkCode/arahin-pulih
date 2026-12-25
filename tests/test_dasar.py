"""Tes cepat tanpa video/model: python -m unittest discover -s tests  (dengan PYTHONPATH=src)."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

from restore_studio import konfigurasi
from restore_studio.langkah import judul
from restore_studio.mesin import ffmpeg as ff

ROOT = Path(__file__).resolve().parents[1]


class TesUkuran(unittest.TestCase):
    def test_vertikal_jadi_1080x1920(self):
        self.assertEqual(ff.ukuran_keluaran(478, 850, 1080), (1080, 1920))

    def test_landscape_tinggi_1080_dan_genap(self):
        w, h = ff.ukuran_keluaran(774, 576, 1080)
        self.assertEqual(h, 1080)
        self.assertEqual(w % 2, 0)


class TesKonfigurasi(unittest.TestCase):
    def test_semua_preset_terbaca(self):
        for nama in konfigurasi.daftar_nama(ROOT / "preset"):
            p = konfigurasi.preset(nama)
            self.assertIn("skala", p, nama)

    def test_batas_aman_punya_kunci_penting(self):
        a = konfigurasi.batas_aman()
        for k in ("suhu_jeda_c", "suhu_lanjut_c", "maks_thread", "hanya_saat_dicas", "ambang_throttle_persen"):
            self.assertIn(k, a)


class TesJudul(unittest.TestCase):
    def test_tanpa_branding_tidak_ada_filter(self):
        self.assertEqual(judul.filter_judul(None, Path("."), 1080, 1920, 0.7, 0), [])

    def test_fade_memakai_offset_segmen(self):
        with tempfile.TemporaryDirectory() as d:
            f = judul.filter_judul({"judul": "Uji", "font_judul": "arial.ttf"}, Path(d), 1080, 1920, 0.7, 20.0)
        self.assertTrue(f and "(t+20.000)" in f[0])


class TesHookRahasia(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("cek", ROOT / ".githooks" / "cek_rahasia.py")
        cls.cek = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.cek)

    def test_file_terlarang(self):
        for f in (".env", "media/hasil/a.mp4", "x/ddcolor.onnx", "kaggle.json"):
            self.assertTrue(self.cek.TERLARANG.search(f), f)
        self.assertTrue(self.cek.BOLEH.search(".env.example"))

    def test_pola_token(self):
        palsu = "KAGGLE_API_TOKEN=" + "a1" * 16
        self.assertTrue(any(p.search(palsu) for _, p in self.cek.POLA))
        self.assertFalse(any(p.search("KAGGLE_API_TOKEN=") for _, p in self.cek.POLA))


if __name__ == "__main__":
    unittest.main()
