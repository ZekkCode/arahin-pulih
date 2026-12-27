<div align="center">

<img src="public/ikon.svg" width="88" alt="Logo Arahin Pulih">

# Arahin Pulih

**Hidupkan lagi video hitam-putih lama — cukup dengan laptop biasa.**

Hilangkan noise dan kedip, warnai dengan AI, naikkan ke HD, beri judul. Semua dalam satu proses
yang bisa dilanjut kapan saja dan menjaga laptopmu tetap aman. Tanpa layanan berbayar, tanpa
upload, tanpa GPU NVIDIA.

[![Lisensi: MIT](https://img.shields.io/badge/license-MIT-2f7d4f.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3572A5.svg)](requirements.txt)
[![Diuji di Windows 11](https://img.shields.io/badge/tested%20on-Windows%2011-0a5a9c.svg)](#pakai-cepat-windows)
[![Model warna: DDColor](https://img.shields.io/badge/colour%20model-DDColor%20ONNX-b0532c.svg)](#terima-kasih)

[English](README.md) | **Bahasa Indonesia**

</div>

![Pelabuhan Tanjung Priok, Batavia: asli vs Arahin Pulih](docs/gambar/batavia-pelabuhan.jpg)

| Singaraja, 1919 | Batavia, Gedung Post en Telegraaf |
|---|---|
| ![Singaraja 1919 sebelum dan sesudah](docs/gambar/singaraja-1919.jpg) | ![Gedung pos Batavia sebelum dan sesudah](docs/gambar/batavia-gedung-pos.jpg) |

<sub>Frame dari video arsip Indonesia yang direstorasi dengan Arahin Pulih untuk halaman
"Indonesia Masa Lampau". Kiri: sumber. Kanan: hasil. Warna adalah tebakan AI, bukan warna asli
sejarah.</sub>

---

## Kenapa dibuat

Halaman arsip sejarah merestorasi video lama setiap hari, biasanya lewat layanan browser berbayar
yang butuh upload, langganan, dan GPU kencang di tempat lain. Arahin Pulih dibuat untuk pekerjaan
yang sama di laptop murah tahun 2019 (Ryzen 5 3500U, Vega 8 terintegrasi, tanpa kartu NVIDIA),
dari awal sampai akhir, gratis.

Batasan itu menentukan semua desainnya: pekerjaan harus selamat walau laptop ditutup, charger
dicabut, atau CPU kepanasan, dan warnanya tetap tidak boleh berkedip.

## Apa yang beda

| | |
|---|---|
| **Penjaga laptop** | Kerja berat hanya saat charger tersambung, prioritas rendah, maksimal 6 dari 8 thread. Saat CPU mulai throttling atau charger dicabut, ffmpeg dan model **dibekukan, bukan dimatikan**, lalu lanjut dari titik yang sama. |
| **Tidak pernah mengulang dari nol** | Tiap pekerjaan dipotong per 10 detik dengan `status.json` atomik. Listrik mati, crash, atau Ctrl+C: jalankan perintah yang sama dan pekerjaan lanjut dari segmen terakhir. Kondisi pewarnaan ikut disimpan, jadi warna di sambungan tetap menyatu. |
| **Warna stabil, panggilan AI lebih sedikit** | DDColor hanya menghitung satu keyframe tiap 8 frame; frame di antaranya mengikuti gerakan lewat optical flow, dengan smoothing dan deteksi pergantian adegan. Pada klip 3.391 frame, model cukup jalan 433 kali, bukan 3.391. |
| **Paham isi frame** | Mendeteksi area film di dalam bar hitam. Yang diwarnai hanya gambarnya, caption putih tetap putih, dan bar hitam bisa dibuang (crop) sebelum di-upscale ke HD. |
| **GPU yang pulih sendiri** | DirectML opsional untuk iGPU AMD/Intel. Kalau GPU hang, sesi dibuat ulang sekali, lalu pindah ke CPU, dan laporan mencatat mesin yang benar-benar dipakai. |
| **Tampilan pita film** | Tampilan lokal dua bahasa (ID/EN). Progres berupa pita film yang berubah dari sepia ke berwarna tiap segmen selesai. Jeda, teruskan, hentikan, laporan, pengaturan batas aman. Menutup jendela tidak menghentikan render. |
| **Laporan yang bisa dicek** | Tiap pekerjaan menulis laporan Markdown + JSON: mesin yang dipakai, kecepatan, rentang suhu CPU, throttling, jeda. |
| **Branding tanpa hard-code** | Judul dan watermark dari profil YAML atau opsi per pekerjaan, lengkap dengan posisi, transparansi, dan fade. |

## Cara kerja

```mermaid
flowchart TD
    A[Video lama] --> B["ffmpeg<br/>abu-abu, deflicker, denoise"]
    B -->|frame mentah| C["DDColor ONNX<br/>keyframe tiap 8 frame<br/>+ optical flow"]
    C -->|frame mentah| D["ffmpeg<br/>upscale HD Lanczos, sharpen,<br/>judul, x264"]
    D --> E["segmen 10 detik<br/>bisa dilanjut"]
    E --> F[MP4 hasil + laporan]
    G(["Penjaga<br/>charger, throttling,<br/>suhu, thread"]) -.jeda / lanjut.-> B
    G -.-> C
    G -.-> D
```

Frame mengalir antarproses lewat pipe, jadi tidak ada ribuan file PNG yang ditulis ke disk.

## Pakai cepat (Windows)

Butuh **Python 3.11+** dan **ffmpeg** di `PATH` (`winget install Gyan.FFmpeg`).

```powershell
git clone https://github.com/ZekkCode/arahin-pulih.git
cd arahin-pulih
.\peluncur\Setup.bat
```

`Setup.bat` membuat `.venv`, memasang dependensi dengan versi yang sudah diuji, lalu menjalankan
cek sistem. Pada pekerjaan pertama, alat menampilkan sumber, ukuran, dan lisensi model DDColor,
lalu bertanya dulu sebelum mengunduhnya (980 MB, dicek ukuran dan CRC32).

Lalu pilih salah satu:

| Peluncur (`peluncur\`) | Isinya |
|---|---|
| `Arahin Pulih.bat` | buka tampilan: video baru, progres pita film, jeda/lanjut, laporan, pengaturan |
| `Arahin Pulih (browser).bat` | tampilan yang sama, dibuka di browser |
| `Pulihkan.bat` | seret video: denoise + warna + HD, tanpa judul |
| `Pulihkan + Judul IMP.bat` | sama, plus judul "Indonesia Masa Lampau" / "fb @IndonesiaPASt" |
| `Pulihkan (mode diam).bat` | lebih pelan, tidak mengganggu saat laptop dipakai |
| `Cek Sistem.bat` | cek ffmpeg, GPU, model, suhu/charger, Kaggle, daftar pekerjaan |

Hasil: `media\hasil\<nama> - restored.mp4`. Laporan: `media\laporan\`. Video asli tidak pernah diubah.

**Terhenti?** (laptop mati, ditutup, Ctrl+C) Jalankan perintah atau peluncur yang sama lagi:
pekerjaan lanjut dari segmen terakhir.

> Windows 11 satu-satunya platform yang sudah diuji. Linux dan macOS belum diuji.

## Perintah terminal

Perintah dan opsi juga punya nama Inggris, misalnya `run`, `check`, `--title`, dan `--crop`.

```powershell
.\peluncur\_python.bat jalankan "lama.mp4"                              # restorasi satu video
.\peluncur\_python.bat jalankan "lama.mp4" --mulai 30 --durasi 5        # tes 5 detik dulu
.\peluncur\_python.bat jalankan "lama.mp4" --potong                     # buang bar hitam
.\peluncur\_python.bat jalankan "lama.mp4" --preset warna-pekat --branding imp-watermark
.\peluncur\_python.bat jalankan "lama.mp4" --judul "Surabaya 1930" --credit "fb @IndonesiaPASt"
.\peluncur\_python.bat gui                                              # buka tampilan
.\peluncur\_python.bat cek
.\peluncur\_python.bat pekerjaan
.\peluncur\_python.bat benchmark "lama.mp4"                             # ukur CPU vs GPU di laptop ini
```

| Opsi | Arti |
|---|---|
| `--preset standar\|warna-pekat\|restorasi-saja\|cepat` | resep di folder `preset\` (bisa diubah / ditambah). `warna-pekat` = warna lebih hidup |
| `--branding imp\|imp-watermark` | profil judul di folder `branding\`. `imp` = judul besar (cocok di bar hitam), `imp-watermark` = kecil di pojok kanan bawah |
| `--judul`, `--credit` | judul kustom untuk satu pekerjaan |
| `--mesin auto\|cpu\|directml\|cuda\|kaggle` | mesin pewarnaan. `directml` = GPU laptop (eksperimental) |
| `--ffmpeg auto\|cpu\|gpu` | mesin denoise/upscale/encode |
| `--potong` | crop ke area film lalu upscale. Jangan dipakai kalau caption ada di bar hitam |
| `--diam` | 2 thread, prioritas sangat rendah |
| `--keluaran path.mp4` | lokasi hasil |

## Pengaman laptop

Diatur di `pengaturan\batas-aman.yaml`:

- kerja berat hanya saat **charger tersambung** (dicabut: otomatis jeda, lanjut saat dicolok lagi)
- maksimal 6 dari 8 thread, prioritas proses rendah
- jeda otomatis kalau CPU **throttling** atau suhu ≥ 85 °C (di laptop pengembang sensor suhu
  hampir tidak berubah, jadi throttling dipakai sebagai patokan utama)
- opsional: istirahat terjadwal tiap N menit

## Kecepatan terukur

Ryzen 5 PRO 3500U + Radeon Vega 8, diukur dengan perintah `benchmark`
(tabel lengkap di [docs/design-decisions.md](docs/design-decisions.md)).

| Tahap | CPU | GPU laptop |
|---|---|---|
| Pewarnaan, 90 frame nyata | 0,75 fps | 2,66 fps (DirectML), tapi hang di 3 dari 6 percobaan, jadi bukan default |
| Denoise + deflicker, 774×576 | 3,9 fps | 3,1 fps (OpenCL) |
| Upscale ke 1452×1080 + encode | 8,1 fps | 3,9 fps (libplacebo + AMF) |

Contoh nyata: klip 113 detik (3.391 frame, di-crop ke 1472×1080) selesai dalam 81 menit di CPU,
tanpa jeda, suhu CPU tertinggi 74 °C, padahal ada aplikasi lain yang ikut memakai CPU.
Kecepatan sangat bergantung pada aplikasi lain yang sedang jalan.

## Rencana

Sudah ada: denoise, deflicker, pewarnaan, upscale, judul, pekerjaan yang bisa dilanjut, penjaga
laptop, tampilan, laporan.

Direncanakan (belum ada):

- [ ] Kaggle T4 dari awal sampai akhir (backend sudah ditulis, belum diuji dengan akun sungguhan)
- [ ] Interpolasi frame ke 60 fps (RIFE)
- [ ] Stabilisasi
- [ ] Perbaikan goresan, debu, dan sobekan
- [ ] Restorasi wajah (orang yang sama saja, diberi label)
- [ ] Mode foto
- [ ] Crop di mode Kaggle

## Pemakaian yang bertanggung jawab

- Pewarnaan AI adalah tebakan. Saat publish, tulis "diwarnai AI", bukan warna asli sejarah.
- Hormati hak atas video yang kamu restorasi. Penghapusan watermark direncanakan hanya untuk tanda
  milikmu sendiri atau konten yang kamu punya haknya.
- Tidak ada tukar wajah dengan orang lain. Fitur wajah nanti hanya untuk orang yang sama dan diberi label.

## Ikut berkontribusi

Issue dan pull request dipersilakan, terutama uji di Linux/macOS, preset baru, dan butir rencana di
atas. Baca [AGENTS.md](AGENTS.md) dulu: berisi aturan proyek untuk manusia maupun agen AI (klaim
harus terukur, pekerjaan harus bisa dilanjut, video sumber tidak boleh disentuh).
[SECURITY.md](SECURITY.md) menjelaskan rahasia dan penanganan data.

## Struktur

```
peluncur\      file .bat untuk diseret video
preset\        resep restorasi (YAML)
branding\      profil judul (YAML)
pengaturan\    batas aman laptop, hasil benchmark
media\         masuk, hasil, siap-publish, kerja (pekerjaan yang bisa dilanjut), laporan
src\           kode program (paket arahin_pulih)
public\        file tampilan (HTML, CSS, JS)
tools\         alat versi lama (masih bisa dipakai)
docs\          keputusan desain, fakta terukur, gambar README
```

## Terima kasih

- [DDColor](https://github.com/piddnad/DDColor) karya Kang dkk. (ICCV 2023, Apache-2.0), model pewarnaan.
  File ONNX diunduh dari rilis [facefusion-assets](https://github.com/facefusion/facefusion-assets).
- [FFmpeg](https://ffmpeg.org/), [ONNX Runtime](https://onnxruntime.ai/), [OpenCV](https://opencv.org/),
  [pywebview](https://pywebview.flowrl.com/).

Lisensi pihak ketiga: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Lisensi

[MIT](LICENSE) © ZekkCode

Kalau Arahin Pulih bermanfaat, beri bintang supaya orang lain juga menemukannya.
