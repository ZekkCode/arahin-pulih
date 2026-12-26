/* Arahin Pulih GUI — tanpa framework. Semua teks lewat kamus T (id/en).
   Data dari server selalu di-escape sebelum masuk innerHTML. */
"use strict";

const TOKEN = document.querySelector('meta[name="rs-token"]').content;
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

/* ---------------------------------------------------------------- kamus */
const T = {
  id: {
    "nav.baru": "Video baru", "nav.pekerjaan": "Pekerjaan", "nav.laporan": "Laporan", "nav.pengaturan": "Pengaturan batas aman",
    "daftar.kosong": "Belum ada pekerjaan.",
    "k.berjalan": "Sedang dikerjakan", "k.jeda": "Dijeda", "k.selesai": "Selesai", "k.terhenti": "Terhenti, bisa dilanjut",
    "k.gagal": "Gagal", "k.baru": "Menyiapkan", "k.disiapkan": "Paket Kaggle disiapkan", "k.dataset-siap": "Dataset Kaggle siap",
    "k.dikirim": "Berjalan di Kaggle", "k.selesai-diambil": "Selesai (Kaggle)",
    "lap.dicas": "Charger tersambung", "lap.baterai": "Memakai baterai — kerja lokal dijeda", "lap.tanpa": "Tanpa baterai",
    "lap.performa": "Performa CPU {v}%", "lap.throttle": "CPU melambat (throttling) {v}%", "lap.suhu": "Suhu CPU {v} °C",
    "lap.beban": "Beban CPU {v}%",
    "baru.judul": "Restorasi video baru", "baru.sub": "Video asli tidak diubah. Hasil disimpan di media/hasil.",
    "baru.video": "Video", "baru.video.ket": "Seret file ke kotak ini, atau pilih dari daftar.",
    "baru.seret": "Seret video ke sini", "baru.seret.ket": "File disalin ke media/masuk", "baru.pilihfile": "Pilih file…",
    "baru.unggah": "Menyalin {nama}…", "baru.daftar": "Video yang sudah ada ({n})", "baru.daftar.kosong": "Belum ada video di media/masuk.",
    "baru.preset": "Resep", "baru.preset.ket": "Bisa diubah di folder preset.",
    "baru.judulvid": "Judul di video", "baru.judulvid.ket": "Muncul di bar hitam bawah, atau dekat bawah kalau video tidak punya bar.",
    "baru.tanpajudul": "Tanpa judul", "baru.kustom": "Judul lain untuk video ini", "baru.teksjudul": "Judul", "baru.tekscredit": "Credit",
    "baru.mesin": "Dikerjakan di", "baru.m.auto": "Laptop", "baru.m.auto.ket": "Mesin dipilih dari hasil benchmark laptop ini.",
    "baru.m.directml": "Laptop + GPU Vega 8", "baru.m.directml.ket": "Pewarnaan ±3,5× lebih cepat, tapi GPU kadang hang; otomatis pindah ke CPU kalau itu terjadi.",
    "baru.m.eks": "eksperimental",
    "baru.m.kaggle": "GPU T4 Kaggle", "baru.m.kaggle.ket": "Laptop boleh dimatikan selama proses. Video diupload sebagai dataset privat.",
    "baru.m.kaggle.belum": "Isi KAGGLE_USERNAME dan KAGGLE_API_TOKEN di file .env dulu, lalu buka ulang Arahin Pulih.",
    "baru.tes": "Coba potongan pendek dulu", "baru.tes.ket": "Untuk melihat hasil warna dan judul sebelum mengerjakan seluruh video.",
    "baru.mulai": "Mulai detik ke-", "baru.durasi": "Lama (detik)",
    "baru.potong": "Buang bar hitam (crop)", "baru.potong.ket": "Gambar dipotong ke area film lalu diperbesar ke HD. Jangan dicentang kalau ada caption di bar hitam.",
    "baru.diam": "Mode diam", "baru.diam.ket": "2 thread, prioritas paling rendah. Lebih lambat, laptop tetap enak dipakai.",
    "baru.tombol": "Mulai restorasi", "baru.memulai": "Memulai…", "baru.pilihdulu": "Pilih video dulu.",
    "baru.model": "Model warna DDColor ({mb} MB, {lis}) belum ada dan akan diunduh dari sumber resminya saat pekerjaan dimulai.",
    "info.ukuran": "{w}×{h}", "info.durasi": "{d}", "info.fps": "{f} fps", "info.audio": "dengan audio", "info.tanpaaudio": "tanpa audio",
    "kaggle.judul": "Kirim ke Kaggle?", "kaggle.upload": "Upload {mb} MB sebagai dataset privat.",
    "kaggle.kuota": "Memakai kuota GPU mingguan akun Kaggle-mu.", "kaggle.hapus": "Setelah hasil diunduh, dataset dan notebook dihapus dari Kaggle. Salinan di laptop tetap ada.",
    "kaggle.judulvid": "Judul ditambahkan di laptop setelah hasil diunduh.", "kaggle.ok": "Kirim ke Kaggle", "batal": "Batal",
    "kaggle.terkirim": "Dikirim ke Kaggle. Pantau di daftar pekerjaan.",
    "d.jeda": "Jeda", "d.teruskan": "Teruskan", "d.hentikan": "Hentikan", "d.lanjutkan": "Lanjutkan dari segmen terakhir",
    "d.bukahasil": "Buka hasil", "d.bukafolder": "Buka folder kerja", "d.ambil": "Ambil hasil dari Kaggle",
    "d.dijeda": "Dijeda:", "d.segmen": "Segmen {a} dari {b}", "d.frame": "Frame", "d.kecepatan": "Kecepatan", "d.sisa": "Perkiraan selesai",
    "d.fps": "{v} frame/detik", "d.lama": "Lama proses", "d.ratarata": "Rata-rata", "d.jumlahjeda": "Jeda otomatis",
    "d.perfmin": "Performa CPU terendah", "d.sesi": "Sesi (termasuk lanjutan)",
    "d.tanpawarna": "tanpa pewarnaan",
    "d.tidaklengkap": "Ada sesi yang dihentikan paksa, jadi lama prosesnya tidak tercatat lengkap.", "d.menghitung": "menghitung…", "d.belum": "—",
    "d.pita.kiri": "Tiap frame = 10 detik video. Sepia: belum dikerjakan. Berwarna: sudah jadi.",
    "d.laptop": "Kondisi laptop", "d.pengerjaan": "Pengerjaan", "d.preset": "Resep", "d.mesin": "Mesin warna",
    "d.area": "Area diwarnai", "d.keluaran": "Ukuran hasil", "d.log": "Catatan proses", "d.hentikan.tanya": "Hentikan pekerjaan ini?",
    "d.hentikan.ket": "Segmen yang sudah jadi disimpan. Pekerjaan bisa dilanjutkan kapan saja.",
    "d.selesai": "Selesai. Hasil ada di media/hasil.", "d.terhenti": "Pekerjaan terhenti. Lanjutkan untuk meneruskan dari segmen terakhir.",
    "lpr.judul": "Laporan", "lpr.sub": "Satu laporan per pekerjaan: mesin, durasi, jeda, kondisi CPU, pengaturan.",
    "lpr.kosong": "Laporan muncul setelah pekerjaan pertama selesai atau terhenti.",
    "set.judul": "Pengaturan batas aman", "set.sub": "Menjaga laptop tetap awet. Berlaku untuk pekerjaan berikutnya.",
    "set.dicas": "Kerja berat hanya saat charger tersambung", "set.thread": "Maksimal thread", "set.thread.ket": "Laptop ini punya {n} thread.",
    "set.prioritas": "Prioritas proses", "set.p.normal": "Normal", "set.p.rendah": "Rendah", "set.p.sangat_rendah": "Sangat rendah",
    "set.throttle": "Jeda kalau performa CPU di bawah (%)", "set.throttle.ket": "Normal di laptop ini: 92–125%. Turun jauh = kepanasan.",
    "set.istirahat": "Lama istirahat saat throttling (menit)", "set.terjadwal": "Istirahat terjadwal tiap (menit, 0 = mati)",
    "set.suhujeda": "Jeda pada suhu (°C)", "set.suhulanjut": "Lanjut pada suhu (°C)",
    "set.suhu.ket": "Sensor suhu laptop ini hampir tidak berubah, jadi throttling yang dipakai sebagai patokan utama.",
    "set.simpan": "Simpan pengaturan", "set.tersimpan": "Pengaturan disimpan.",
    "tes": "tes",
    "galat.server": "Arahin Pulih tidak merespons. Pastikan jendela terminal Arahin Pulih masih terbuka.",
  },
  en: {
    "nav.baru": "New video", "nav.pekerjaan": "Jobs", "nav.laporan": "Reports", "nav.pengaturan": "Safety limits",
    "daftar.kosong": "No jobs yet.",
    "k.berjalan": "Working", "k.jeda": "Paused", "k.selesai": "Done", "k.terhenti": "Stopped, can resume",
    "k.gagal": "Failed", "k.baru": "Preparing", "k.disiapkan": "Kaggle package ready", "k.dataset-siap": "Kaggle dataset ready",
    "k.dikirim": "Running on Kaggle", "k.selesai-diambil": "Done (Kaggle)",
    "lap.dicas": "Charger connected", "lap.baterai": "On battery — local work paused", "lap.tanpa": "No battery",
    "lap.performa": "CPU performance {v}%", "lap.throttle": "CPU throttling {v}%", "lap.suhu": "CPU temperature {v} °C",
    "lap.beban": "CPU load {v}%",
    "baru.judul": "Restore a new video", "baru.sub": "The original video is never changed. Results go to media/hasil.",
    "baru.video": "Video", "baru.video.ket": "Drop a file on the box, or pick one from the list.",
    "baru.seret": "Drop a video here", "baru.seret.ket": "The file is copied to media/masuk", "baru.pilihfile": "Choose file…",
    "baru.unggah": "Copying {nama}…", "baru.daftar": "Videos already here ({n})", "baru.daftar.kosong": "No videos in media/masuk yet.",
    "baru.preset": "Recipe", "baru.preset.ket": "Editable in the preset folder.",
    "baru.judulvid": "Title on the video", "baru.judulvid.ket": "Placed in the bottom black bar, or near the bottom if there is none.",
    "baru.tanpajudul": "No title", "baru.kustom": "A different title for this video", "baru.teksjudul": "Title", "baru.tekscredit": "Credit",
    "baru.mesin": "Run on", "baru.m.auto": "Laptop", "baru.m.auto.ket": "Engines picked from this laptop's benchmark.",
    "baru.m.directml": "Laptop + Vega 8 GPU", "baru.m.directml.ket": "Colouring about 3.5× faster, but the GPU sometimes hangs; it switches to CPU automatically.",
    "baru.m.eks": "experimental",
    "baru.m.kaggle": "Kaggle T4 GPU", "baru.m.kaggle.ket": "You can turn the laptop off meanwhile. The video is uploaded as a private dataset.",
    "baru.m.kaggle.belum": "Fill KAGGLE_USERNAME and KAGGLE_API_TOKEN in the .env file, then reopen Arahin Pulih.",
    "baru.tes": "Try a short clip first", "baru.tes.ket": "Check colours and title before processing the whole video.",
    "baru.mulai": "Start at second", "baru.durasi": "Length (seconds)",
    "baru.potong": "Remove black bars (crop)", "baru.potong.ket": "Crops to the film area, then upscales to HD. Leave off when a caption sits in the black bar.",
    "baru.diam": "Quiet mode", "baru.diam.ket": "2 threads, lowest priority. Slower, laptop stays responsive.",
    "baru.tombol": "Start restoring", "baru.memulai": "Starting…", "baru.pilihdulu": "Choose a video first.",
    "baru.model": "The DDColor colour model ({mb} MB, {lis}) is not here yet and will be downloaded from its official source when the job starts.",
    "info.ukuran": "{w}×{h}", "info.durasi": "{d}", "info.fps": "{f} fps", "info.audio": "with audio", "info.tanpaaudio": "no audio",
    "kaggle.judul": "Send to Kaggle?", "kaggle.upload": "Upload {mb} MB as a private dataset.",
    "kaggle.kuota": "Uses your Kaggle account's weekly GPU quota.", "kaggle.hapus": "After the result is downloaded, the dataset and notebook are deleted from Kaggle. The copy on your laptop stays.",
    "kaggle.judulvid": "The title is added on the laptop after download.", "kaggle.ok": "Send to Kaggle", "batal": "Cancel",
    "kaggle.terkirim": "Sent to Kaggle. Follow it in the job list.",
    "d.jeda": "Pause", "d.teruskan": "Continue", "d.hentikan": "Stop", "d.lanjutkan": "Resume from last segment",
    "d.bukahasil": "Open result", "d.bukafolder": "Open work folder", "d.ambil": "Download result from Kaggle",
    "d.dijeda": "Paused:", "d.segmen": "Segment {a} of {b}", "d.frame": "Frame", "d.kecepatan": "Speed", "d.sisa": "Estimated finish",
    "d.fps": "{v} frames/s", "d.lama": "Processing time", "d.ratarata": "Average", "d.jumlahjeda": "Automatic pauses",
    "d.perfmin": "Lowest CPU performance", "d.sesi": "Sessions (incl. resumes)",
    "d.tanpawarna": "no colouring",
    "d.tidaklengkap": "A session was force-stopped, so its duration was not recorded.", "d.menghitung": "calculating…", "d.belum": "—",
    "d.pita.kiri": "Each frame = 10 seconds of video. Sepia: not done yet. Colour: finished.",
    "d.laptop": "Laptop condition", "d.pengerjaan": "Processing", "d.preset": "Recipe", "d.mesin": "Colour engine",
    "d.area": "Coloured area", "d.keluaran": "Output size", "d.log": "Process log", "d.hentikan.tanya": "Stop this job?",
    "d.hentikan.ket": "Finished segments are kept. You can resume at any time.",
    "d.selesai": "Done. The result is in media/hasil.", "d.terhenti": "Job stopped. Resume to continue from the last segment.",
    "lpr.judul": "Reports", "lpr.sub": "One report per job: engine, duration, pauses, CPU condition, settings.",
    "lpr.kosong": "Reports appear after the first job finishes or stops.",
    "set.judul": "Safety limits", "set.sub": "Keeps the laptop healthy. Applies to the next job.",
    "set.dicas": "Heavy work only while charging", "set.thread": "Maximum threads", "set.thread.ket": "This laptop has {n} threads.",
    "set.prioritas": "Process priority", "set.p.normal": "Normal", "set.p.rendah": "Low", "set.p.sangat_rendah": "Lowest",
    "set.throttle": "Pause when CPU performance drops below (%)", "set.throttle.ket": "Normal on this laptop: 92–125%. A big drop means overheating.",
    "set.istirahat": "Rest length when throttling (minutes)", "set.terjadwal": "Scheduled rest every (minutes, 0 = off)",
    "set.suhujeda": "Pause at temperature (°C)", "set.suhulanjut": "Resume at temperature (°C)",
    "set.suhu.ket": "This laptop's temperature sensor barely changes, so throttling is the main signal.",
    "set.simpan": "Save settings", "set.tersimpan": "Settings saved.",
    "tes": "test",
    "galat.server": "Arahin Pulih is not responding. Make sure the Arahin Pulih terminal window is still open.",
  },
};
let bahasa = localStorage.getItem("rs-bahasa") || "id";
const t = (k, v = {}) => (T[bahasa][k] ?? T.id[k] ?? k).replace(/\{(\w+)\}/g, (_, n) => v[n] ?? "");

function terapkanBahasa() {
  document.documentElement.lang = bahasa;
  $$("[data-t]").forEach((el) => (el.textContent = t(el.dataset.t)));
  $$("[data-bahasa]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.bahasa === bahasa)));
}

/* ---------------------------------------------------------------- server */
async function api(path, opsi = {}) {
  const r = await fetch("/api/" + path, {
    ...opsi,
    headers: { ...(opsi.body && !(opsi.body instanceof Blob) ? { "Content-Type": "application/json" } : {}), "X-RS-Token": TOKEN, ...(opsi.headers || {}) },
  }).catch(() => { throw new Error(t("galat.server")); });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.galat || r.statusText);
  return data;
}
const post = (path, body = {}) => api(path, { method: "POST", body: JSON.stringify(body) });

function kabar(teks, galat = false) {
  const el = $("#pesan");
  el.textContent = teks;
  el.className = "pesan" + (galat ? " galat" : "");
  el.hidden = false;
  clearTimeout(kabar._t);
  kabar._t = setTimeout(() => (el.hidden = true), galat ? 7000 : 3500);
}

function tanya(judul, isiHtml, ok, batal = t("batal")) {
  return new Promise((selesai) => {
    $("#dialog-judul").textContent = judul;
    $("#dialog-isi").innerHTML = isiHtml;
    $("#dialog-ok").textContent = ok;
    $("#dialog-batal").textContent = batal;
    const latar = $("#dialog-latar");
    latar.hidden = false;
    $("#dialog-ok").focus();
    const tutup = (v) => { latar.hidden = true; document.removeEventListener("keydown", esc_); selesai(v); };
    const esc_ = (e) => { if (e.key === "Escape") tutup(false); };
    document.addEventListener("keydown", esc_);
    $("#dialog-ok").onclick = () => tutup(true);
    $("#dialog-batal").onclick = () => tutup(false);
  });
}

/* ---------------------------------------------------------------- format */
const angka = (v, d = 0) => (v == null ? "?" : Number(v).toLocaleString(bahasa === "id" ? "id-ID" : "en-GB", { maximumFractionDigits: d, minimumFractionDigits: d }));
function durasi(detik) {
  if (detik == null) return "?";
  const m = Math.floor(detik / 60), s = Math.round(detik % 60);
  return m >= 60 ? `${Math.floor(m / 60)}:${String(m % 60).padStart(2, "0")}:${String(s).padStart(2, "0")}` : `${m}:${String(s).padStart(2, "0")}`;
}
function jamSelesai(eta) {
  if (!eta) return t("d.menghitung");
  const d = new Date(Date.now() + eta * 1000);
  const jam = d.toLocaleTimeString(bahasa === "id" ? "id-ID" : "en-GB", { hour: "2-digit", minute: "2-digit" });
  const besok = d.toDateString() !== new Date().toDateString();
  return besok ? `${jam} (${bahasa === "id" ? "besok" : "tomorrow"})` : jam;
}
function namaPreset(n) {
  const s = String(n).replace(/-/g, " ");
  return s.charAt(0).toUpperCase() + s.slice(1);
}
function keadaanTampil(p) {
  if (p.hidup && (p.jeda || p.dijeda_manual)) return "jeda";
  return p.keadaan;
}

/* ---------------------------------------------------------------- sidebar */
let INFO = null;
let PEKERJAAN = [];

function gambarDaftar() {
  const ul = $("#daftar-pekerjaan");
  if (!PEKERJAAN.length) { ul.innerHTML = `<li class="kosong-kecil">${esc(t("daftar.kosong"))}</li>`; return; }
  const aktif = location.hash.split("/")[2];
  ul.innerHTML = PEKERJAAN.map((p) => {
    const k = keadaanTampil(p);
    const ket = p.hidup && p.progres ? `${angka(p.progres.persen, 1)}%, ${t("k." + k).toLowerCase()}` : t("k." + k);
    return `<li><a href="#/pekerjaan/${encodeURIComponent(p.folder)}" ${decodeURIComponent(aktif || "") === p.folder ? 'aria-current="page"' : ""}>
      <span class="titik ${esc(k)}"></span><span class="nama" title="${esc(p.nama)}">${esc(p.nama)}</span>
      <span class="ket">${esc((p.jenis === "kaggle" ? "Kaggle: " : "") + ket + (p.tes ? ` (${t("tes")})` : ""))}</span></a></li>`;
  }).join("");
}

function gambarLaptop(s) {
  if (!s || s.galat) return;
  const baris = [];
  if (s.dicas === true) baris.push(`<p>${esc(t("lap.dicas"))}</p>`);
  else if (s.dicas === false) baris.push(`<p class="buruk">${esc(t("lap.baterai"))}</p>`);
  if (s.performa_cpu_persen != null) {
    const turun = s.performa_cpu_persen < 70;
    baris.push(`<p class="${turun ? "buruk" : ""}">${esc(t(turun ? "lap.throttle" : "lap.performa", { v: angka(s.performa_cpu_persen) }))}</p>`);
  }
  if (s.beban_cpu_persen != null) baris.push(`<p>${esc(t("lap.beban", { v: angka(s.beban_cpu_persen) }))}</p>`);
  if (s.suhu_cpu_c != null) baris.push(`<p>${esc(t("lap.suhu", { v: angka(s.suhu_cpu_c) }))}</p>`);
  $("#kondisi-laptop").innerHTML = baris.join("");
}

async function segarkan() {
  try {
    PEKERJAAN = await api("pekerjaan");
    gambarDaftar();
    const s = await api("sensor");
    gambarLaptop(s);
  } catch (e) { /* server mati: dilaporkan saat aksi */ }
}

/* ---------------------------------------------------------------- tampilan: video baru */
let pilihanVideo = null;

async function tampilBaru() {
  const isi = $("#isi");
  INFO = INFO || (await api("info"));
  const video = await api("video");
  const kaggleSiap = INFO.kaggle_siap;
  const rek = INFO.benchmark?.rekomendasi || {};
  isi.innerHTML = `
    <header class="kepala"><div><h1>${esc(t("baru.judul"))}</h1><p class="sub">${esc(t("baru.sub"))}</p></div></header>
    <form id="form-baru" novalidate>
      <section class="bagian"><h2>${esc(t("baru.video"))}</h2><p class="petunjuk">${esc(t("baru.video.ket"))}</p>
        <div class="slot" id="slot" tabindex="0" role="button">
          <strong>${esc(t("baru.seret"))}</strong><span class="ket">${esc(t("baru.seret.ket"))}</span>
          ${window.pywebview ? `<button type="button" class="tombol" id="pilih-file">${esc(t("baru.pilihfile"))}</button>` : ""}
          <progress id="unggah-progres" max="100" value="0" hidden></progress>
          <input type="file" id="input-file" accept="video/*" hidden>
        </div>
        <div id="terpilih"></div>
        <details class="daftar-video" ${video.length ? "open" : ""}><summary>${esc(t("baru.daftar", { n: video.length }))}</summary>
          <div class="pilihan" id="daftar-video">${video.length ? video.map((v) => `
            <label><input type="radio" name="video" value="${esc(v.path)}"><span>${esc(v.nama)}</span>
            <span class="ket">${angka(v.mb, 1)} MB, ${esc(v.folder)}</span></label>`).join("") : `<p class="ket">${esc(t("baru.daftar.kosong"))}</p>`}</div>
        </details>
      </section>

      <section class="bagian"><h2>${esc(t("baru.preset"))}</h2><p class="petunjuk">${esc(t("baru.preset.ket"))}</p>
        <div class="pilihan">${INFO.preset.map((p) => `
          <label><input type="radio" name="preset" value="${esc(p.nama)}" ${p.nama === "standar" ? "checked" : ""}>
          <span>${esc(namaPreset(p.nama))}</span><span class="ket">${esc(p.deskripsi)}</span></label>`).join("")}</div>
      </section>

      <section class="bagian"><h2>${esc(t("baru.judulvid"))}</h2><p class="petunjuk">${esc(t("baru.judulvid.ket"))}</p>
        <div class="pilihan">
          <label><input type="radio" name="judulmode" value="" checked><span>${esc(t("baru.tanpajudul"))}</span></label>
          ${INFO.branding.map((b) => `<label><input type="radio" name="judulmode" value="b:${esc(b.nama)}">
            <span>${esc(b.judul || b.nama)}</span><span class="ket">${esc(b.credit || "")}</span></label>`).join("")}
          <label><input type="radio" name="judulmode" value="kustom"><span>${esc(t("baru.kustom"))}</span></label>
        </div>
        <div id="judul-kustom" class="baris" hidden>
          <div class="medan"><label for="teks-judul">${esc(t("baru.teksjudul"))}</label><input type="text" id="teks-judul" maxlength="120"></div>
          <div class="medan"><label for="teks-credit">${esc(t("baru.tekscredit"))}</label><input type="text" id="teks-credit" maxlength="120"></div>
        </div>
      </section>

      <section class="bagian"><h2>${esc(t("baru.mesin"))}</h2>
        <div class="pilihan">
          <label><input type="radio" name="mesin" value="auto" checked><span>${esc(t("baru.m.auto"))}</span>
            <span class="ket">${esc(t("baru.m.auto.ket"))}${rek.onnx ? ` (${esc(rek.onnx)} + ffmpeg ${esc(rek.ffmpeg)})` : ""}</span></label>
          ${INFO.mesin.includes("directml") ? `<label><input type="radio" name="mesin" value="directml">
            <span>${esc(t("baru.m.directml"))} <span class="label-eks">${esc(t("baru.m.eks"))}</span></span>
            <span class="ket">${esc(t("baru.m.directml.ket"))}</span></label>` : ""}
          <label><input type="radio" name="mesin" value="kaggle" ${kaggleSiap ? "" : "disabled"}><span>${esc(t("baru.m.kaggle"))}</span>
            <span class="ket">${esc(kaggleSiap ? t("baru.m.kaggle.ket") : t("baru.m.kaggle.belum"))}</span></label>
        </div>
      </section>

      <section class="bagian" id="bagian-potong">
        <label class="centang"><input type="checkbox" id="potong"><span><strong>${esc(t("baru.potong"))}</strong><br><span class="ket">${esc(t("baru.potong.ket"))}</span></span></label>
      </section>
      <section class="bagian">
        <label class="centang"><input type="checkbox" id="tes"><span><strong>${esc(t("baru.tes"))}</strong><br><span class="ket">${esc(t("baru.tes.ket"))}</span></span></label>
        <div id="tes-isi" class="baris" hidden>
          <div class="medan"><label for="tes-mulai">${esc(t("baru.mulai"))}</label><input type="number" id="tes-mulai" min="0" step="1" value="0"></div>
          <div class="medan"><label for="tes-durasi">${esc(t("baru.durasi"))}</label><input type="number" id="tes-durasi" min="1" max="60" step="1" value="5"></div>
        </div>
      </section>
      <section class="bagian" id="bagian-diam">
        <label class="centang"><input type="checkbox" id="diam"><span><strong>${esc(t("baru.diam"))}</strong><br><span class="ket">${esc(t("baru.diam.ket"))}</span></span></label>
      </section>
      ${INFO.model_siap ? "" : `<p class="bagian petunjuk">${esc(t("baru.model", { mb: INFO.model_info.ukuran_mb, lis: INFO.model_info.lisensi }))}</p>`}
      <button type="submit" class="tombol utama" id="tombol-mulai">${esc(t("baru.tombol"))}</button>
    </form>`;

  const form = $("#form-baru");
  form.addEventListener("change", (e) => {
    if (e.target.name === "video") pilihVideo(e.target.value);
    if (e.target.name === "judulmode") $("#judul-kustom").hidden = e.target.value !== "kustom";
    if (e.target.id === "tes") $("#tes-isi").hidden = !e.target.checked;
    if (e.target.name === "mesin") { $("#bagian-diam").hidden = e.target.value === "kaggle"; $("#bagian-potong").hidden = e.target.value === "kaggle"; }
  });
  form.addEventListener("submit", kirimBaru);

  const slot = $("#slot");
  ["dragenter", "dragover"].forEach((ev) => slot.addEventListener(ev, (e) => { e.preventDefault(); slot.classList.add("aktif"); }));
  ["dragleave", "drop"].forEach((ev) => slot.addEventListener(ev, () => slot.classList.remove("aktif")));
  slot.addEventListener("drop", (e) => { e.preventDefault(); if (e.dataTransfer.files[0]) unggah(e.dataTransfer.files[0]); });
  slot.addEventListener("click", (e) => { if (e.target.id !== "pilih-file") $("#input-file").click(); });
  slot.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); $("#input-file").click(); } });
  $("#input-file").addEventListener("change", (e) => e.target.files[0] && unggah(e.target.files[0]));
  $("#pilih-file")?.addEventListener("click", async () => {
    const p = await window.pywebview.api.pilih_video();
    if (p) pilihVideo(p);
  });
  if (pilihanVideo) pilihVideo(pilihanVideo);
}

async function pilihVideo(path) {
  pilihanVideo = path;
  $$('input[name="video"]').forEach((r) => (r.checked = r.value === path));
  const el = $("#terpilih");
  if (!el) return;
  const nama = path.split(/[\\/]/).pop();
  el.innerHTML = `<div class="terpilih"><strong>${esc(nama)}</strong><span>…</span></div>`;
  try {
    const i = await api("probe?path=" + encodeURIComponent(path));
    el.innerHTML = `<div class="terpilih"><strong>${esc(nama)}</strong>
      <span>${esc(t("info.ukuran", { w: i.lebar, h: i.tinggi }))}</span><span>${esc(durasi(i.durasi))}</span>
      <span>${esc(t("info.fps", { f: angka(i.fps, 2) }))}</span><span>${esc(t(i.ada_audio ? "info.audio" : "info.tanpaaudio"))}</span>
      <span>${angka(i.mb, 1)} MB</span></div>`;
    pilihVideo.info = i;
  } catch (e) { el.innerHTML = `<div class="terpilih"><strong class="buruk">${esc(e.message)}</strong></div>`; }
}

function unggah(file) {
  const bar = $("#unggah-progres");
  bar.hidden = false;
  kabar(t("baru.unggah", { nama: file.name }));
  const xhr = new XMLHttpRequest();
  xhr.open("PUT", "/api/unggah?nama=" + encodeURIComponent(file.name));
  xhr.setRequestHeader("X-RS-Token", TOKEN);
  xhr.upload.onprogress = (e) => { if (e.lengthComputable) bar.value = (e.loaded / e.total) * 100; };
  xhr.onload = () => {
    bar.hidden = true;
    const d = JSON.parse(xhr.responseText || "{}");
    if (xhr.status !== 200) return kabar(d.galat || "Upload gagal", true);
    pilihanVideo = d.path;
    tampilBaru();
  };
  xhr.onerror = () => { bar.hidden = true; kabar(t("galat.server"), true); };
  xhr.send(file);
}

async function kirimBaru(e) {
  e.preventDefault();
  if (!pilihanVideo) return kabar(t("baru.pilihdulu"), true);
  const f = e.target;
  const judulmode = f.judulmode.value;
  const body = {
    video: pilihanVideo, preset: f.preset.value, mesin: f.mesin.value,
    branding: judulmode.startsWith("b:") ? judulmode.slice(2) : null,
    judul: judulmode === "kustom" ? $("#teks-judul").value : null,
    credit: judulmode === "kustom" ? $("#teks-credit").value : null,
    tes: $("#tes").checked, mulai: $("#tes-mulai").value, durasi: $("#tes-durasi").value, diam: $("#diam").checked, potong: $("#potong").checked,
  };
  if (body.mesin === "kaggle") {
    const mb = pilihVideo.info?.mb ?? "?";
    const ok = await tanya(t("kaggle.judul"), `<ul><li>${esc(t("kaggle.upload", { mb: angka(mb) }))}</li><li>${esc(t("kaggle.kuota"))}</li>
      <li>${esc(t("kaggle.hapus"))}</li>${judulmode ? `<li>${esc(t("kaggle.judulvid"))}</li>` : ""}</ul>`, t("kaggle.ok"));
    if (!ok) return;
    body.setuju_kaggle = true;
  }
  const tombol = $("#tombol-mulai");
  tombol.disabled = true;
  tombol.textContent = t("baru.memulai");
  try {
    const r = await post("pekerjaan", body);
    if (r.jenis === "kaggle") { kabar(t("kaggle.terkirim")); await segarkan(); }
    else if (r.folder) { await segarkan(); location.hash = "#/pekerjaan/" + encodeURIComponent(r.folder); }
  } catch (err) { kabar(err.message, true); }
  finally { tombol.disabled = false; tombol.textContent = t("baru.tombol"); }
}

/* ---------------------------------------------------------------- tampilan: detail pekerjaan */
let detailAktif = null;
let thumbVersi = {};

async function tampilDetail(folder) {
  detailAktif = folder;
  thumbVersi = {};
  $("#isi").innerHTML = `<header class="kepala"><div><h1>…</h1></div></header>`;
  await gambarDetail(folder, true);
}

async function gambarDetail(folder, penuh = false) {
  let d;
  try { d = await api("pekerjaan/" + encodeURIComponent(folder)); }
  catch (e) { $("#isi").innerHTML = `<div class="kosong"><h1>${esc(e.message)}</h1></div>`; return; }
  if (detailAktif !== folder) return;
  const k = keadaanTampil(d);
  const st = d.status || {};
  const prog = d.progres || {};
  const jml = d.jumlah_segmen || 0;
  const selesaiSet = new Set(st.segmen_selesai || []);
  const ukuran = st.lebar ? [st.lebar, st.tinggi] : st.ukuran_keluaran || [4, 3];
  const potret = ukuran[1] > ukuran[0];
  const riwayat = st.riwayat || [];
  const total_detik = riwayat.reduce((a, r) => a + (r.durasi_detik || 0), 0);
  const durasiLengkap = riwayat.length > 0 && riwayat.every((r) => r.durasi_detik);
  const jeda = riwayat.reduce((a, r) => a + (r.penjaga?.jumlah_jeda || 0), 0);
  const perfMin = riwayat.map((r) => r.penjaga?.performa_cpu_min_persen).filter((v) => v != null);
  const segAktif = d.hidup ? prog.segmen ?? [...Array(jml).keys()].find((i) => !selesaiSet.has(i)) : null;

  const tombol = [];
  if (d.jenis === "kaggle") {
    if (d.keadaan === "dikirim") tombol.push(`<button class="tombol utama" data-aksi="ambil">${esc(t("d.ambil"))}</button>`);
  } else {
    if (d.hidup && !d.dijeda_manual) tombol.push(`<button class="tombol" data-aksi="jeda">${esc(t("d.jeda"))}</button>`);
    if (d.hidup && d.dijeda_manual) tombol.push(`<button class="tombol utama" data-aksi="teruskan">${esc(t("d.teruskan"))}</button>`);
    if (d.hidup) tombol.push(`<button class="tombol bahaya" data-aksi="hentikan">${esc(t("d.hentikan"))}</button>`);
    if (d.bisa_dilanjut) tombol.push(`<button class="tombol utama" data-aksi="lanjutkan">${esc(t("d.lanjutkan"))}</button>`);
  }
  if (d.keadaan === "selesai" || d.keadaan === "selesai-diambil") tombol.push(`<button class="tombol utama" data-buka="${esc(d.keluaran)}">${esc(t("d.bukahasil"))}</button>`);

  const jedaTeks = d.dijeda_manual ? (bahasa === "id" ? "dijeda manual" : "paused manually") : d.jeda?.alasan;

  const kepala = `
    <header class="kepala"><div><h1>${esc(d.nama)}</h1>
      <p class="sub">${esc(t("k." + k))}${d.tes ? ` (${esc(t("tes"))})` : ""}${jml ? ", " + esc(t("d.segmen", { a: Math.min(jml, (d.segmen_selesai || 0) + (d.hidup ? 1 : 0)) || 0, b: jml }).toLowerCase()) : ""}</p></div>
      <div class="aksi">${tombol.join("")}</div></header>`;
  const sedangJeda = Boolean(jedaTeks && d.hidup);
  const html = `
    ${jedaTeks && d.hidup ? `<p class="tanda-jeda"><strong>${esc(t("d.dijeda"))}</strong><span>${esc(jedaTeks)}</span></p>` : ""}
    ${d.keadaan === "terhenti" ? `<p class="tanda-jeda"><span>${esc(t("d.terhenti"))}</span></p>` : ""}
    ${jml ? `<div class="pita" id="pita"><ol>${[...Array(jml).keys()].map((i) => {
      const jadi = selesaiSet.has(i);
      return `<li class="sel ${potret ? "potret" : ""} ${jadi ? "jadi" : "belum"} ${i === segAktif ? "aktif" : ""}" data-k="${i}">
        <img alt="" data-src="/api/thumb/${encodeURIComponent(folder)}/${i}.jpg?v=${jadi ? "w" : "s"}">
        <span class="nomor">${i + 1}</span>${i === segAktif ? '<span class="isian"></span>' : ""}</li>`;
    }).join("")}</ol></div>
    <p class="pita-ket"><span>${esc(t("d.pita.kiri"))}</span></p>` : ""}
    ${d.hidup || d.keadaan !== "selesai" ? `<dl class="angka">
      <div><dt>${esc(t("d.frame"))}</dt><dd>${prog.frame != null ? `${angka(prog.frame)} / ${angka(prog.total)}` : t("d.belum")}</dd></div>
      <div><dt>${esc(t("d.kecepatan"))}</dt><dd>${d.hidup && prog.fps && !sedangJeda ? esc(t("d.fps", { v: angka(prog.fps, 2) })) : t("d.belum")}</dd></div>
      <div><dt>${esc(t("d.sisa"))}</dt><dd>${sedangJeda ? esc(t("k.jeda")) : d.hidup ? esc(jamSelesai(prog.eta_detik)) : t("d.belum")}</dd></div>
    </dl>` : `<dl class="angka">
      <div><dt>${esc(t("d.frame"))}</dt><dd>${angka(st.total_frame)}</dd></div>
      <div><dt>${esc(t("d.lama"))}</dt><dd>${total_detik ? esc((durasiLengkap ? "" : "> ") + durasi(total_detik)) : t("d.belum")}</dd></div>
      <div><dt>${esc(t("d.ratarata"))}</dt><dd>${durasiLengkap ? esc(t("d.fps", { v: angka(st.total_frame / total_detik, 2) })) : `<span title="${esc(t("d.tidaklengkap"))}">${t("d.belum")}</span>`}</dd></div>
    </dl>`}
    <div class="dua-kolom">
      <section class="blok"><h2>${esc(t("d.pengerjaan"))}</h2><dl>
        <dt>${esc(t("d.preset"))}</dt><dd>${esc(namaPreset(d.preset || "-"))}</dd>
        <dt>${esc(t("d.mesin"))}</dt><dd>${esc(mesinTerakhir(st))}</dd>
        <dt>${esc(t("d.area"))}</dt><dd>${st.wilayah ? esc(`${st.wilayah[2]}×${st.wilayah[3]}`) : "-"}</dd>
        <dt>${esc(t("d.keluaran"))}</dt><dd>${st.ukuran_keluaran ? esc(st.ukuran_keluaran.join("×")) : "-"}</dd>
      </dl></section>
      <section class="blok"><h2>${esc(t("d.laptop"))}</h2><dl id="blok-laptop">${d.hidup ? blokLaptop(prog) : `
        <dt>${esc(t("d.jumlahjeda"))}</dt><dd>${angka(jeda)}</dd>
        <dt>${esc(t("d.perfmin"))}</dt><dd class="${perfMin.length && Math.min(...perfMin) < 70 ? "buruk" : ""}">${perfMin.length ? angka(Math.min(...perfMin)) + "%" : t("d.belum")}</dd>
        <dt>${esc(t("d.sesi"))}</dt><dd>${angka(riwayat.length)}</dd>`}</dl></section>
    </div>
    <details class="bagian" ${d.keadaan === "gagal" ? "open" : ""}><summary>${esc(t("d.log"))}</summary><pre class="log" id="log">${esc(d.log || "")}</pre></details>`;

  const pitaLama = !penuh ? $("#pita") : null;
  const logBuka = $("details.bagian")?.open;
  const logGulir = $("#log")?.scrollTop;
  if (penuh || !$("#d-kepala")) $("#isi").innerHTML = `<div id="d-kepala"></div><div id="d-badan"></div>`;
  const elKepala = $("#d-kepala");
  if (elKepala.dataset.html !== kepala) {      // tombol hanya diganti kalau memang berubah (klik tidak meleset)
    elKepala.innerHTML = kepala;
    elKepala.dataset.html = kepala;
    $$("[data-aksi]", elKepala).forEach((b) => b.addEventListener("click", () => aksi(folder, b.dataset.aksi, d)));
    $$("[data-buka]", elKepala).forEach((b) => b.addEventListener("click", () => post("buka", { path: b.dataset.buka }).catch((e) => kabar(e.message, true))));
  }
  $("#d-badan").innerHTML = html;
  if (logBuka) { $("details.bagian").open = true; if (logGulir != null) $("#log").scrollTop = logGulir; }
  let pita = $("#pita");
  if (pita && pitaLama && $$(".sel", pitaLama).length === $$(".sel", pita).length) {
    // pertahankan pita lama (gambar & posisi gulir); hanya perbarui sel yang berubah
    $$(".sel", pita).forEach((baru, i) => {
      const lama = $$(".sel", pitaLama)[i];
      const srcBaru = $("img", baru).dataset.src;
      const imgLama = $("img", lama);
      lama.className = baru.className;
      if (!imgLama || imgLama.dataset.src !== srcBaru) { lama.replaceWith(baru); }
      else { $(".isian", lama)?.remove(); const isi = $(".isian", baru); if (isi) lama.append(isi); }
    });
    pita.replaceWith(pitaLama);
    pita = pitaLama;
  }
  muatThumb();
  if (pita) {
    if (penuh && segAktif != null) $(`.sel[data-k="${segAktif}"]`, pita)?.scrollIntoView({ inline: "center", block: "nearest" });
    const isian = $(".sel.aktif .isian", pita);
    if (isian && prog.frame != null && d.status?.segmen_selesai) {
      const perSeg = (prog.total || 1) / jml;
      const dalam = prog.frame - (d.segmen_selesai || 0) * perSeg;
      isian.style.width = Math.max(0, Math.min(100, (dalam / perSeg) * 100)) + "%";
    }
  }
}

function muatThumb() {
  $$("img[data-src]").forEach((img) => {
    if (img.getAttribute("src") === img.dataset.src) return;
    img.onerror = () => { img.removeAttribute("src"); };
    img.src = img.dataset.src;
  });
}

function mesinTerakhir(st) {
  const r = (st.riwayat || []).slice(-1)[0];
  if (!r) return "-";
  let m = r.mesin_onnx === "-" ? t("d.tanpawarna") : r.mesin_onnx;
  if (r.pindah_ke_cpu) m += " → cpu";
  return `${m} / ffmpeg ${r.mode_ffmpeg} / ${r.thread} thread`;
}

function blokLaptop(p) {
  const s = p && p.diperbarui ? p : {};
  const r = [];
  if (s.dicas != null) r.push(`<dt>${bahasa === "id" ? "Daya" : "Power"}</dt><dd class="${s.dicas ? "" : "buruk"}">${esc(t(s.dicas ? "lap.dicas" : "lap.baterai"))}</dd>`);
  if (s.performa_cpu_persen != null) r.push(`<dt>CPU</dt><dd class="${s.performa_cpu_persen < 70 ? "buruk" : ""}">${esc(t(s.performa_cpu_persen < 70 ? "lap.throttle" : "lap.performa", { v: angka(s.performa_cpu_persen) }))}</dd>`);
  if (s.suhu_cpu_c != null) r.push(`<dt>${bahasa === "id" ? "Suhu" : "Temp."}</dt><dd>${angka(s.suhu_cpu_c)} °C</dd>`);
  return r.join("") || `<dt>—</dt><dd></dd>`;
}

async function aksi(folder, a, d) {
  try {
    if (a === "hentikan") {
      const ok = await tanya(t("d.hentikan.tanya"), `<p>${esc(t("d.hentikan.ket"))}</p>`, t("d.hentikan"));
      if (!ok) return;
    }
    if (a === "ambil") await post("kaggle/ambil", { id: d.id });
    else await post(`pekerjaan/${encodeURIComponent(folder)}/${a}`);
    await segarkan();
    await gambarDetail(folder);
  } catch (e) { kabar(e.message, true); }
}

/* ---------------------------------------------------------------- tampilan: laporan & pengaturan */
function md(teks) {
  // penerjemah Markdown kecil untuk laporan buatan Arahin Pulih sendiri (input di-escape dulu)
  const baris = esc(teks).split("\n");
  let out = "", tabel = false, kode = false, daftar = false;
  const inline = (s) => s.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/`([^`]+)`/g, "<code>$1</code>").replace(/_(.+?)_/g, "<em>$1</em>");
  for (const b of baris) {
    if (b.startsWith("```")) { out += kode ? "</pre>" : "<pre>"; kode = !kode; continue; }
    if (kode) { out += b + "\n"; continue; }
    if (b.startsWith("|")) {
      const sel = b.split("|").slice(1, -1).map((x) => x.trim());
      if (sel.every((x) => /^-+$/.test(x))) continue;
      if (!tabel) { out += "<table><thead><tr>" + sel.map((x) => `<th>${inline(x)}</th>`).join("") + "</tr></thead><tbody>"; tabel = true; continue; }
      out += "<tr>" + sel.map((x) => `<td>${inline(x)}</td>`).join("") + "</tr>"; continue;
    } else if (tabel) { out += "</tbody></table>"; tabel = false; }
    if (b.startsWith("- ")) { if (!daftar) { out += "<ul>"; daftar = true; } out += `<li>${inline(b.slice(2))}</li>`; continue; }
    else if (daftar) { out += "</ul>"; daftar = false; }
    const h = b.match(/^(#{1,3}) (.*)/);
    if (h) out += `<h${h[1].length}>${inline(h[2])}</h${h[1].length}>`;
    else if (b.trim()) out += `<p>${inline(b)}</p>`;
  }
  return out + (tabel ? "</tbody></table>" : "") + (daftar ? "</ul>" : "");
}

async function tampilLaporan(nama) {
  const daftar = await api("laporan");
  let isi = `<header class="kepala"><div><h1>${esc(t("lpr.judul"))}</h1><p class="sub">${esc(t("lpr.sub"))}</p></div></header>`;
  if (!daftar.length) isi += `<p class="petunjuk">${esc(t("lpr.kosong"))}</p>`;
  isi += `<ul class="daftar-laporan">${daftar.map((l) => `<li><a href="#/laporan/${encodeURIComponent(l.nama)}">${esc(l.nama.replace(/\.md$/, ""))}<span>${esc(l.waktu.replace("T", " "))}</span></a></li>`).join("")}</ul>`;
  if (nama) {
    const l = await api("laporan/" + encodeURIComponent(nama));
    isi += `<article class="dok">${md(l.isi)}</article>`;
  }
  $("#isi").innerHTML = isi;
}

async function tampilPengaturan() {
  const a = await api("pengaturan");
  INFO = INFO || (await api("info"));
  const n = INFO.sensor?.jumlah_thread || 8;
  const pil = (k) => `<option value="${k}" ${a.prioritas === k ? "selected" : ""}>${esc(t("set.p." + k))}</option>`;
  const angkaMedan = (id, label, nilai, min, max, ket = "") => `
    <div class="medan"><label for="${id}">${esc(label)}</label><input type="number" id="${id}" name="${id}" value="${esc(nilai)}" min="${min}" max="${max}" step="1">
    ${ket ? `<span class="ket">${esc(ket)}</span>` : ""}</div>`;
  $("#isi").innerHTML = `
    <header class="kepala"><div><h1>${esc(t("set.judul"))}</h1><p class="sub">${esc(t("set.sub"))}</p></div></header>
    <form id="form-set" class="bagian">
      <label class="centang bagian"><input type="checkbox" name="hanya_saat_dicas" ${a.hanya_saat_dicas ? "checked" : ""}><span>${esc(t("set.dicas"))}</span></label>
      ${angkaMedan("maks_thread", t("set.thread"), a.maks_thread, 1, n, t("set.thread.ket", { n }))}
      <div class="medan"><label for="prioritas">${esc(t("set.prioritas"))}</label><select id="prioritas" name="prioritas">${["normal", "rendah", "sangat_rendah"].map(pil).join("")}</select></div>
      ${angkaMedan("ambang_throttle_persen", t("set.throttle"), a.ambang_throttle_persen, 30, 100, t("set.throttle.ket"))}
      ${angkaMedan("istirahat_throttle_menit", t("set.istirahat"), a.istirahat_throttle_menit, 1, 60)}
      ${angkaMedan("istirahat_tiap_menit", t("set.terjadwal"), a.istirahat_tiap_menit, 0, 600)}
      <div class="baris">${angkaMedan("suhu_jeda_c", t("set.suhujeda"), a.suhu_jeda_c, 60, 100)}${angkaMedan("suhu_lanjut_c", t("set.suhulanjut"), a.suhu_lanjut_c, 50, 95)}</div>
      <p class="petunjuk">${esc(t("set.suhu.ket"))}</p>
      <button type="submit" class="tombol utama">${esc(t("set.simpan"))}</button>
    </form>`;
  $("#form-set").addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = e.target;
    const body = { hanya_saat_dicas: f.hanya_saat_dicas.checked, prioritas: f.prioritas.value };
    ["maks_thread", "ambang_throttle_persen", "istirahat_throttle_menit", "istirahat_tiap_menit", "suhu_jeda_c", "suhu_lanjut_c"].forEach((k) => (body[k] = Number(f[k].value)));
    try { await post("pengaturan", body); kabar(t("set.tersimpan")); } catch (err) { kabar(err.message, true); }
  });
}

/* ---------------------------------------------------------------- rute */
async function rute() {
  const [, hal, arg] = location.hash.split("/");
  detailAktif = null;
  $$(".nav-bawah a").forEach((a) => a.toggleAttribute("aria-current", a.getAttribute("href") === `#/${hal}`));
  try {
    if (hal === "baru") await tampilBaru();
    else if (hal === "pekerjaan" && arg) await tampilDetail(decodeURIComponent(arg));
    else if (hal === "laporan") await tampilLaporan(arg && decodeURIComponent(arg));
    else if (hal === "pengaturan") await tampilPengaturan();
    else {
      await segarkan();
      const hidup = PEKERJAAN.find((p) => p.hidup);
      location.hash = hidup ? "#/pekerjaan/" + encodeURIComponent(hidup.folder) : "#/baru";
      return;
    }
  } catch (e) { kabar(e.message, true); }
  gambarDaftar();
  $("#isi").focus({ preventScroll: true });
}

$$("[data-bahasa]").forEach((b) => b.addEventListener("click", () => {
  bahasa = b.dataset.bahasa;
  localStorage.setItem("rs-bahasa", bahasa);
  terapkanBahasa();
  rute();
}));
window.addEventListener("hashchange", rute);
document.addEventListener("dragover", (e) => e.preventDefault());
document.addEventListener("drop", (e) => e.preventDefault());

terapkanBahasa();
segarkan().then(rute);
setInterval(async () => {
  await segarkan();
  if (detailAktif && $("#dialog-latar").hidden) await gambarDetail(detailAktif);
}, 4000);
