"""Langkah-langkah pipeline. Urutan tetap (lihat docs/design-decisions.md Q13):
stabilisasi -> denoise -> goresan -> watermark -> warna -> wajah -> upscale -> interpolasi -> judul -> encode.
Fase 1 baru mengimplementasikan: denoise, warna, upscale, judul, encode.
Langkah yang belum diimplementasikan TIDAK boleh diklaim tersedia.
"""
TERSEDIA = ["denoise", "warna", "skala", "judul", "encode"]
