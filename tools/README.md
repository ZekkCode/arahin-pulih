# Restore-Video: restorasi & pewarnaan video hitam-putih (lokal, gratis)

Tool ini jalan sepenuhnya di laptop kamu: tanpa langganan, tanpa upload, tanpa batas durasi.
File asli **tidak pernah diubah**. Hasilnya disimpan di sebelah file asli dengan nama
`<nama> - restored (warna).mp4`.

## Yang dikerjakan

1. **Denoise + deflicker**: menghaluskan grain/noise kompresi dan kedipan kecerahan film lama.
2. **Pewarnaan AI (DDColor)**: AI mewarnai satu "keyframe" tiap 8 frame. Frame di antaranya
   mengikuti gerakan lewat optical flow. Warna di-smooth antar-keyframe supaya tidak berkedip
   dan di-reset otomatis saat adegan berganti. Teks/caption putih tetap putih.
3. **Upscale ke 1080p + sharpen**: pakai Lanczos + CAS (tanpa AI generatif, jadi tidak ada wajah
   atau tulisan palsu yang dikarang).
4. **Encode H.264**: audio asli disalin tanpa diubah.

## Cara pakai

**Pertama kali saja:** klik dua kali `Setup.bat`. Ini menginstal `onnxruntime`, `opencv-python`,
`numpy` dan mendownload model DDColor (~980 MB) ke `%USERPROFILE%\.video-restore\models\`.
Checksum-nya dicek otomatis.

**Setiap ada video baru:** seret (drag) file video ke salah satu launcher:

- `Restore-Video.bat`: restorasi + warna + HD, tanpa teks tambahan.
- `Restore-Video + Judul IMP.bat`: sama, plus judul **"Indonesia Masa Lampau"** dan **"fb @IndonesiaPASt"**.
  Kalau video punya bar hitam di bawah film (format vertikal Reels/TikTok), judul otomatis
  ditaruh di tengah bar itu. Kalau tidak ada, judul ditaruh di dekat bagian bawah.

Video vertikal otomatis jadi **1080×1920**, landscape jadi tinggi **1080**. Kalau film hanya
mengisi sebagian frame (ada bar hitam / caption di luar film), hanya area film yang diwarnai.

> Catatan: kalau nama file mengandung `&` dan tidak ada spasi (mis. `batavia-b&w.mp4`),
> drag-and-drop ke .bat bisa gagal karena aturan cmd.exe. Ganti nama filenya (mis. `batavia-bw.mp4`)
> atau jalankan lewat terminal (lihat di bawah).

Lewat terminal (PowerShell), dari folder `tools`:

```powershell
python restore_video.py "D:\video\lama.mp4"
```

Tes dulu 10 detik sebelum render full (hasilnya diberi akhiran `[test ...]`):

```powershell
python restore_video.py "D:\video\lama.mp4" --start 60 --duration 10
```

## Opsi yang sering diubah

| Opsi | Default | Fungsi |
|---|---|---|
| `--denoise off/light/medium/strong` | `medium` | Kekuatan penghalus noise. `strong` untuk film yang sangat kotor, `light` kalau sudah bersih. |
| `--saturation 1.2` | `1.0` | Warna lebih pekat (1.2) atau lebih kalem (0.8). |
| `--max-chroma 60` | `45` | Batas kepekatan warna. Naikkan kalau warna terasa pudar, `0` = tanpa batas. |
| `--color-every 4` | `8` | AI mewarnai lebih sering: lebih akurat di gerakan cepat, tapi ~2x lebih lambat. |
| `--smooth 0.7` | `0.5` | Warna lebih stabil (tidak berkedip) tapi lebih lambat menyesuaikan diri. |
| `--size 1440` | `1080` | Sisi pendek output (1080 = HD, 1440 = 2K). `0` = resolusi asli. |
| `--title "Teks"` | - | Judul besar, mis. `--title "Indonesia Masa Lampau"`. |
| `--credit "Teks"` | - | Teks kecil di bawah judul, mis. `--credit "fb @IndonesiaPASt"`. |
| `--title-y 0.9` | otomatis | Posisi vertikal judul (0 = atas, 1 = bawah). |
| `--title-scale 0.06` | `0.07` | Ukuran judul relatif lebar video. |
| `--title-font impact.ttf` | `georgiab.ttf` | Font judul (dari `C:\Windows\Fonts`). Credit: `--credit-font`. |
| `--title-color white` | krem | Warna judul. Credit: `--credit-color` (default emas). |
| `--color-region full` | `auto` | Area yang diwarnai. `auto` mendeteksi film dan mengabaikan bar hitam. |
| `--sharpen 0.5` | `0.35` | Ketajaman setelah upscale (0-1). |
| `--grain 4` | `0` | Tambah grain film halus supaya tidak terlihat "plastik". |
| `--no-color` | - | Hanya restorasi (denoise + upscale), tanpa pewarnaan. |
| `--no-deflicker` | - | Matikan deflicker (kalau ada adegan yang memang sengaja gelap-terang). |
| `--crf 14` | `16` | Kualitas encode (lebih kecil = lebih bagus, file lebih besar). |

Lihat semua opsi: `python restore_video.py -h`

## Kecepatan (Ryzen 5 3500U, CPU saja)

- Denoise: ~2-3 frame/detik
- Pewarnaan + upscale: ~1-1.5 frame/detik

Jadi video 5 menit butuh sekitar **2-3 jam total**. Biarkan laptop menyala dan terhubung ke charger.
Kalau proses berhenti di tengah jalan, jalankan lagi perintah yang sama: hasil denoise yang sudah
jadi (di folder `work\<nama>\`) akan dipakai ulang. Folder `work` boleh dihapus setelah selesai.

## Batasan yang perlu diketahui

- **Warna adalah tebakan AI**, bukan warna asli sejarah. Model kadang salah tebak (misal pohon
  jadi merah seperti flamboyan, atau baju jadi biru). Kalau ada adegan yang salah warna, turunkan
  `--saturation` atau `--max-chroma` supaya kesalahannya tidak terlalu mencolok.
- Detail yang sudah hilang karena kompresi (video hasil re-upload YouTube) tidak bisa dikembalikan.
  File sumber dengan kualitas lebih tinggi selalu memberi hasil lebih bagus.
- Watermark dan caption yang sudah menempel di gambar tidak bisa dihapus.
