# Desain tampilan Arahin Pulih

Catatan untuk siapa pun (manusia atau agen AI) yang mengubah tampilan. Tujuannya: tetap punya
identitas sendiri, tidak terlihat seperti template.

## Subjek dan tugas utama

- Subjek: restorasi film arsip Indonesia (hitam-putih → berwarna).
- Pengguna: satu pemilik, di laptop Windows.
- Tugas utama: memulai pekerjaan dan memantau dengan tenang bahwa laptop aman.

## Arah: meja cahaya

| Token | Nilai | Dipakai untuk |
|---|---|---|
| `--meja` | `#E3E8E6` | latar (kaca lightbox, abu kehijauan dingin) |
| `--kaca` | `#F1F4F3` | permukaan terangkat (pilihan, input, laporan) |
| `--tinta` | `#22363B` | teks & aksi utama |
| `--tinta-2` | `#557077` | teks sekunder |
| `--sepia` | `#9A8462` | materi sumber / belum diproses |
| `--pensil` | `#B8322B` | HANYA tanda: jeda, peringatan, segmen aktif, fokus keyboard |
| `--acetate` | `#2B2520` | pita film |

Huruf: satu keluarga, **Bahnschrift** (bawaan Windows, tanpa unduhan). Sumbu lebar `wdth 75`
untuk judul & angka, lebar normal untuk teks. Angka tabular.

## Elemen andalan (satu saja)

Progres = **pita film** gelap dengan lubang sprocket. Satu sel = satu segmen 10 detik. Belum
dikerjakan: frame sumber sepia redup. Selesai: frame hasil berwarna asli. Segmen aktif: garis
pensil merah + isian progres. Pita tidak digambar ulang tiap refresh; hanya sel yang berubah.

## Larangan (sudah diputuskan)

- Tidak ada label huruf kapital, eyebrow, pemisah titik tengah "A · B", panah "→" di tombol.
- Tidak ada kartu ber-bayangan seragam, gradien dekoratif, atau animasi masuk per bagian.
- Merah pensil tidak dipakai untuk dekorasi.
- Angka yang tidak diketahui ditampilkan "—", bukan ditebak (mis. durasi sesi yang dimatikan paksa).

## Teknis

- CSP ketat: tanpa skrip/gaya inline. Ubah gaya lewat `gaya.css` atau properti `el.style` di JS.
- Semua teks lewat kamus `T` (id/en) di `app.js`. Semua data server di-escape (`esc`).
- Tombol aksi di header hanya diganti kalau isinya berubah (supaya klik tidak meleset saat refresh 4 detik).
