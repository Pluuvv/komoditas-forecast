# B4 — Visual Stratum (komoditas-forecast)

Repo: https://github.com/Pluuvv/komoditas-forecast
Brief keempat dan terakhir. **Kerjakan hanya B4.** Prasyarat: B1–B3 selesai dan lolos. Baca `Brief_Final_komoditas-forecast.md` bagian 8.

## 1. Tujuan

Mengubah tampilan menjadi **Stratum**, tagline "Layers of data. Depth of insight.", bergaya Finexy. **Visual only: fungsi dan angka tidak berubah.** Ukuran keberhasilan: semua angka dan perilaku identik sebelum dan sesudah.

## 2. Temuan dari kode saat ini

1. Tema ada terpusat di `app/_theme.py` (477 baris): token Forest/Cream (`forest_900 #0B3D2E`, `cream_50 #F7F9F3`, emas `#E9C46A`/`#D4A017`) dan CSS. `CHART_PALETTE` memakai emas dan earth, yang bertentangan dengan aturan baru (emas hanya di logo).
2. Semua halaman memanggil `apply_theme`, `style_plotly`, `render_sidebar_status` dari `_theme.py`. Navigasi sekarang lewat sidebar bawaan Streamlit.
3. `.streamlit/config.toml` ada dan perlu diperiksa saat menyesuaikan tema dasar.
4. **`REDESIGN_BRIEF.md` yang disebut di brief final tidak ada di repo** (tidak ditemukan di working tree maupun riwayat commit yang ada). Brief final menyebut dokumen itu ditulis untuk app lama dan harus direvisi dulu. Karena tidak ada, Gerbang A membuat spesifikasi visual baru dari bagian 4 di bawah, bukan merevisi file yang tidak ada. Kalau file itu ada di tempat lain (mis. di luar repo), minta ke pemilik repo.

## 3. Aturan utama (WAJIB)

1. **Per gerbang, berhenti dan laporkan.**
2. **Boleh disentuh:** `app/_theme.py`, `.streamlit/config.toml`, CSS/aset visual di `app/`, penataan layout dan komponen tampilan di halaman, `docs/`.
3. **Tidak boleh disentuh:** `src/`, `pipeline/`, `.github/`, `data/`, `notebooks/`, dan **logika** di halaman (perhitungan, filter, query, pemilihan default, teks klaim). Kalau perubahan visual memaksa mengubah logika, **catat dan tanya**.
4. **Fungsi dan angka identik.** Bukti wajib: sebelum mulai, simpan snapshot angka tiap halaman (DataFrame yang dirender, nilai kartu, data grafik). Setelah selesai, bandingkan; selisih harus nol.
5. Jangan menambah fitur, halaman, atau mengubah isi teks klaim/label jujur dari B3 (mis. keterangan coverage, label backtest).
6. Aksesibilitas dasar: kontras teks cukup, warna bukan satu-satunya pembawa makna (badge regime ada teks), tampilan terbaca di layar sempit.
7. Tidak ada secret di log, file, atau commit.

## 4. Spesifikasi visual

| Elemen | Nilai |
| --- | --- |
| Nama dan tagline | Stratum — "Layers of data. Depth of insight." |
| Latar shell | `#E9EAEC` |
| Kartu | putih `#FFFFFF`, radius 20px |
| Aksen utama | lime `#B4F04B` |
| Garis tipis / elemen kecil | `#84CC16` (lime #B4F04B terlalu terang untuk garis tipis) |
| Hijau tua | `#0F5B2E` |
| Teks / hitam | `#111111` |
| Emas | **hanya di logo** |
| Navigasi | pill horizontal di atas lewat `st.page_link`, sidebar bawaan disembunyikan |

Aturan turunan:
- Palet grafik Plotly dibangun ulang dari token di atas tanpa emas (usul: hitam, hijau tua, lime, serta abu netral untuk seri pembanding). Seri yang harus dibedakan banyak (6 komoditas) memakai kombinasi warna **dan** gaya garis/penanda agar tetap terbaca.
- Pita interval memakai warna seri dengan transparansi; label coverage tetap tampil.
- Badge regime: Tinggi dan Rendah dibedakan teks dan warna.
- Merah/hijau untuk naik/turun tetap punya penanda tambahan (tanda +/−, panah).
- Logo (emas) dan tagline di header; favicon mengikuti.

## 5. Verifikasi

- Tes snapshot angka sebelum/sesudah (aturan 3.4), dijalankan sebagai skrip atau tes yang tidak bergantung jaringan.
- `python -m pytest tests` tetap lolos; smoke test halaman dari B3 lolos.
- Cek manual per halaman pada lebar desktop dan sempit, mode data kosong (track record live kosong), dan data basi.
- Cek kontras teks utama terhadap kartu putih dan shell abu.

## 6. Di luar cakupan B4

Fitur baru, perubahan model, pipeline, data, isi analisis, dan verifikasi literatur.

## 7. Gerbang kerja

**Gerbang A — Spesifikasi dan snapshot.** Tulis `docs/b4-visual-spec.md` (menggantikan `REDESIGN_BRIEF.md` yang tidak ada) dan simpan snapshot angka semua halaman. **Berhenti.**

**Gerbang B — Token, shell, navigasi.** `_theme.py`, config, header Stratum, nav pill, palet grafik. Tunjukkan satu halaman sebelum/sesudah. **Berhenti.**

**Gerbang C — Halaman satu per satu.** Terapkan ke 5 halaman, laporkan bukti snapshot per halaman. **Berhenti.**

**Gerbang D — Penutup.** Perbandingan snapshot penuh, `docs/b4-selesai.md` berisi apa yang berubah dan yang sengaja tidak disentuh.

## 8. Kriteria selesai

- [ ] 5 halaman memakai token Stratum; emas hanya di logo.
- [ ] Nav pill horizontal lewat `st.page_link` berfungsi di semua halaman.
- [ ] Snapshot angka dan perilaku identik sebelum/sesudah (selisih nol).
- [ ] Tes lolos; tampilan baik di desktop, layar sempit, dan keadaan kosong.
- [ ] `git diff` tidak menyentuh `src/`, `pipeline/`, `.github/`, `data/`, `notebooks/`.
- [ ] Tidak ada secret di log, file, atau commit.

## 9. Output yang diharapkan dari AI

1. `docs/b4-visual-spec.md`, `docs/b4-selesai.md`.
2. Di setiap gerbang: file yang diubah, perintah, **bukti nyata** (snapshot, tangkapan layar).
3. Daftar hal yang tidak cocok dengan brief beserta alasannya.

**Kalau ragu antara "tampilan lebih bagus" dan "angka atau fungsi tetap sama", pilih angka dan fungsi tetap sama.**
