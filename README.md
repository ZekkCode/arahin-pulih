# Arahin Pulih

> Nama lama: Restore Studio. Paket Python `arahin_pulih`, variabel `ARAHIN_PULIH_*`, repo GitHub `arahin-pulih`.

Alat pribadi untuk merestorasi video lama: **hilangkan noise & kedip, warnai dengan AI, naikkan ke HD,
beri judul**. Jalan di laptop sendiri (CPU, GPU opsional) dan nantinya bisa dibantu GPU T4 gratis
dari Kaggle. Hanya jalan saat kamu perintah, bukan 24 jam.

> Pewarnaan AI adalah **tebakan** model, bukan warna asli sejarah. Saat publish, tulis "diwarnai AI".

## Pakai cepat (Windows)

1. Sekali saja: klik dua kali `peluncur\Setup.bat` (membuat `.venv` dan memasang dependensi).
2. Klik dua kali **`peluncur\Arahin Pulih.bat`** untuk membuka tampilan (jendela desktop), atau
   seret video langsung ke salah satu peluncur:

| Peluncur | Isinya |
|---|---|
| `Arahin Pulih.bat` | buka tampilan: video baru, progres pita film, jeda/lanjut, laporan, pengaturan |
| `Arahin Pulih (browser).bat` | tampilan yang sama, dibuka di browser |
| `Pulihkan.bat` | seret video: denoise + warna + HD, tanpa judul |
| `Pulihkan + Judul IMP.bat` | sama, plus judul "Indonesia Masa Lampau" / "fb @IndonesiaPASt" |
| `Pulihkan (mode diam).bat` | lebih pelan, tidak mengganggu saat laptop dipakai |
| `Cek Sistem.bat` | cek ffmpeg, GPU, model, suhu/charger, Kaggle, daftar pekerjaan |

### Tampilan

- Dua bahasa (ID/EN), hanya bisa dibuka dari laptop ini (127.0.0.1).
- Progres tampil sebagai **pita film**: tiap frame = 10 detik video, sepia = belum, berwarna = sudah jadi.
- Tombol **Jeda / Teruskan / Hentikan / Lanjutkan dari segmen terakhir**.
- Menutup tampilan **tidak** menghentikan render. Buka lagi kapan saja untuk melihat progresnya.

Hasil: `media\hasil\<nama> - restored.mp4`. Laporan: `media\laporan\`.
Video asli tidak pernah diubah.

**Terhenti?** (laptop mati, ditutup, Ctrl+C) Jalankan perintah/peluncur yang sama lagi:
pekerjaan **lanjut dari segmen terakhir**, tidak mengulang dari awal.

## Perintah terminal

```powershell
.\peluncur\_python.bat jalankan "D:\video\lama.mp4"
.\peluncur\_python.bat jalankan "lama.mp4" --branding imp
.\peluncur\_python.bat jalankan "lama.mp4" --judul "Surabaya 1930" --credit "fb @IndonesiaPASt"
.\peluncur\_python.bat jalankan "lama.mp4" --mulai 30 --durasi 5      # tes 5 detik dulu
.\peluncur\_python.bat jalankan "lama.mp4" --preset cepat              # pratinjau cepat
.\peluncur\_python.bat jalankan "lama.mp4" --potong                    # buang bar hitam, crop ke area film
.\peluncur\_python.bat jalankan "lama.mp4" --preset warna-pekat --branding imp-watermark
.\peluncur\_python.bat gui                                           # buka tampilan
.\peluncur\_python.bat cek
.\peluncur\_python.bat pekerjaan
.\peluncur\_python.bat benchmark "lama.mp4"                           # ukur CPU vs GPU di laptop ini
```

| Opsi | Arti |
|---|---|
| `--preset standar\|warna-pekat\|restorasi-saja\|cepat` | isi di folder `preset\` (bisa diubah / ditambah). `warna-pekat` = warna lebih hidup |
| `--branding imp\|imp-watermark` | profil judul di folder `branding\`. `imp` = judul besar (cocok di bar hitam), `imp-watermark` = kecil di pojok kanan bawah |
| `--judul`, `--credit` | judul kustom untuk satu pekerjaan |
| `--mesin auto\|cpu\|directml` | mesin pewarnaan. `directml` = GPU laptop (eksperimental, lihat bawah) |
| `--ffmpeg auto\|cpu\|gpu` | mesin denoise/upscale/encode |
| `--diam` | 2 thread, prioritas sangat rendah |
| `--potong` | buang bar hitam: crop ke area film lalu upscale. Jangan dipakai kalau caption ada di bar hitam |
| `--keluaran path.mp4` | lokasi hasil |

## Pengaman laptop

Diatur di `pengaturan\batas-aman.yaml`:

- kerja berat hanya saat **charger tersambung** (kalau dicabut: otomatis jeda, lanjut saat dicolok lagi)
- maksimal 6 dari 8 thread, prioritas proses rendah
- jeda otomatis kalau CPU **throttling** (tanda kepanasan) atau suhu ≥ 85 °C
  (catatan: sensor suhu laptop ini hampir tidak berubah, jadi throttling yang dipakai sebagai patokan utama)
- opsional: istirahat terjadwal tiap N menit

Saat jeda, proses dibekukan, bukan dimatikan, jadi tidak ada kerja yang diulang.

## Kecepatan (diukur di Ryzen 5 3500U + Vega 8)

| Tahap | CPU | GPU laptop |
|---|---|---|
| Pewarnaan (90 frame nyata) | 0,75 fps | 2,66 fps (DirectML) — **kadang hang**, jadi bukan default |
| Denoise + deflicker | 3,9 fps | 3,1 fps (OpenCL) — lebih lambat |
| Upscale + encode | 8,1 fps | 3,9 fps — lebih lambat |

Aplikasi lain sangat berpengaruh: saat Google Drive sync, TeleDrive dan IDE aktif, kecepatan bisa
turun ke ~0,25 fps. Untuk render panjang, tutup aplikasi berat atau pakai Kaggle (segera).

Kalau memakai `--mesin directml` dan GPU hang, alat otomatis membuat ulang sesi GPU, lalu pindah ke
CPU kalau masih gagal. Laporan mencatat mesin yang benar-benar dipakai.

## Kaggle (dalam pengerjaan)

Isi `.env` (salin dari `.env.example`, ikuti petunjuk di dalamnya). Alat selalu **bertanya dulu**
sebelum upload video atau memakai kuota GPU, dan menghapus dataset di Kaggle setelah hasil diunduh.

## Struktur

```
peluncur\      file .bat untuk diseret video
preset\        resep restorasi (YAML)
branding\      profil judul (YAML)
pengaturan\    batas aman laptop, hasil benchmark
media\         masuk, hasil, siap-publish, kerja (pekerjaan yang bisa dilanjut), laporan
src\           kode program
tools\         alat versi lama (masih bisa dipakai)
docs\          keputusan desain, fakta terukur
```

Untuk agen AI: baca `AGENTS.md`. Keamanan: `SECURITY.md`.
