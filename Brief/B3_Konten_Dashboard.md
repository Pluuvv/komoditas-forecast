# B3 — Konten Dashboard 5 Halaman (Stratum / komoditas-forecast)

Repo: https://github.com/Pluuvv/komoditas-forecast
Brief ketiga dari 4. **Kerjakan hanya B3.** Prasyarat: B1 dan B2 selesai. Baca `Brief_Final_komoditas-forecast.md`, `docs/b1-selesai.md`, `docs/b2-selesai.md`.

## 1. Tujuan

Mengganti dashboard lama (data harian, 5 komoditas) menjadi 5 halaman yang menjawab pertanyaan persona: **"Eksposur komoditas dan kurs kita bulan ini seberapa berisiko, dan ke mana arahnya?"** B3 mengurus isi dan fungsi. Gaya visual final dikerjakan di B4, jadi B3 memakai tema yang ada.

## 2. Temuan dari kode saat ini

1. App lama: `Home.py` (168 baris) + 4 halaman: `1_Forecast`, `2_Model_Comparison`, `3_Direction_Classifier`, `4_ASEANstats`. Semuanya membaca tabel lama (`prices`, `forecasts`, `metrics`, `clf_metrics`, `feature_importance`, `fx_usdidr`) lewat `app/_loader.py` (`load_table` + `st.cache_data`).
2. `app/_theme.py` (477 baris) berisi token tema Forest/Cream dan CSS. Dipakai semua halaman.
3. `COMMODITIES` di `src/config.py` masih 5 komoditas yfinance dan dipakai app lama. Daftar 6 seri baru harus ditambahkan berdampingan oleh B1 (bukan menimpa), dan B3 beralih ke daftar baru.
4. `data/aseanstats.csv`: 59.924 baris, 2008–2023, 10 negara pelapor, 239 mitra, 4 kategori (Fuels, Metals, Minerals, Stone and Glass). Kolom `is_intra_asean` menandai 4.870 baris intra-ASEAN. Setiap arus intra-ASEAN tercatat dari dua sisi (ekspor pelapor dan impor mitra), jadi total dagang terhitung dobel. README dan judul halaman lama menyebut "Mineral & Batu Bara", padahal data berisi 4 kategori.
5. Satuan `*_usd_thousand`: total impor Fuels seluruh ASEAN 2022 terbaca sekitar 328 miliar USD bila diasumsikan ribu USD, dan ekspor Fuels Indonesia 2022 sekitar 67 miliar USD. Wajar, tetapi **belum diverifikasi ke sumber luar** (item "belum beres" di brief final). Cek dulu, jangan diasumsikan.
6. Hanya Fuels yang bisa dihubungkan ke harga (Brent dan batu bara). Sawit, gandum, kedelai tidak ada kategori HS padanannya di data ini.

## 3. Aturan utama (WAJIB)

1. **Per gerbang, berhenti dan laporkan.**
2. **Boleh disentuh:** `app/` (ini giliran B3), `src/` untuk fungsi baca/hitung ringan, `tests/`, `docs/`. Halaman **tidak melatih model**; hanya membaca hasil dari DB/cache (prinsip yang sudah ada).
3. **Tidak boleh disentuh:** isi model dan evaluasi dari B2 (baca saja), `data/aseanstats.csv`, `notebooks/`, gaya visual (warna, font, layout shell; itu B4). Pakai tema yang ada.
4. **Angka di dashboard berasal dari tabel hasil B1/B2, bukan dihitung ulang berbeda.** Kalau butuh turunan (Δ1M, indeks base=100, drawdown), hitung di fungsi yang bisa dites.
5. Backtest dan live **tidak pernah dicampur**. Fungsi baca `forecast_log` default `kind='live'`; backtest hanya muncul dengan label jelas "Backtest (historis)".
6. Setiap halaman menampilkan **umur data** per seri dari `data_freshness`. Seri yang basi diberi penanda, bukan disembunyikan.
7. Jangan klaim lebih dari yang dibuktikan: kalau model tidak lebih baik dari Naive, halaman bilang begitu.
8. Jangan menghapus halaman/kode lama sebelum halaman pengganti lolos verifikasi; hapus di gerbang penutup dan catat apa yang dihapus.
9. Tidak ada secret di log, file, atau commit.

## 4. Halaman

Nama file mengikuti pola Streamlit multi-page; navigasi memakai `st.page_link`.

### 4.1 Home
- 6 kartu harga: harga terakhir, Δ1M, Δ3M, badge regime (Tinggi/Rendah), umur data.
- Toggle **USD / IDR** (IDR = harga USD × rata-rata kurs bulan itu; kalau kurs NULL tampilkan USD dan beri catatan).
- Grafik indeks base=100 untuk 6 seri dengan pilihan rentang 1Y/3Y/5Y/10Y/ALL (base di awal rentang terpilih).
- 4 kartu ringkasan modul (Forecast, Akurasi, Risiko, ASEAN) yang menaut ke halaman masing-masing.

### 4.2 Forecast
- Pilih komoditas, model (Naive, ETS, SARIMA/ARIMA, LightGBM, Ensemble), horizon 1–6.
- Grafik riwayat + forecast dengan pita interval. Label interval sesuai coverage aktual dari B2 (bukan otomatis "95%").
- Expected change (% dari harga terakhir), tabel forecast, tanggal data terakhir.
- **Model default** = yang terbaik menurut rasio MAE di CV untuk seri dan horizon itu; tampilkan alasannya. Kalau tidak ada yang mengalahkan Naive, default Naive dan tampilkan pesan jujur.

### 4.3 Akurasi Model
- Tabel rasio MAE model/Naive (mean ± std, win-rate) per seri dan horizon 1, 3, 6.
- Coverage aktual vs nominal.
- **Track record live:** forecast live yang realisasinya sudah ada (join `target_date` ke tabel harga saat dibaca). Boleh kosong saat demo; tampilkan keadaan kosong yang menjelaskan kapan terisi.
- **Backtest** di bagian terpisah dengan label jelas.

### 4.4 Risiko dan Regime
- Regime terkini per seri, probabilitas regime tinggi bulan depan, volatilitas rolling, drawdown dari puncak.
- Harga dalam IDR (dengan catatan kurs hanya konteks).
- Koefisien Logistic Regression (arah dan besar pengaruh) dan baseline mayoritas, dengan AUC dan balanced accuracy. Bahasa jujur kalau modelnya hanya sedikit di atas baseline.

### 4.5 ASEAN & Komoditas
- Toggle **tanpa intra-ASEAN** (default: tanpa intra untuk menghindari hitungan dobel; jelaskan di halaman).
- Ekspor-impor per kategori, mitra utama, neraca perdagangan, trade intensity.
- **Dekomposisi harga vs volume hanya untuk Fuels.** Indeks harga = Brent dan batu bara bobot 50:50, dengan sensitivitas 30:70 dan 70:30 ditampilkan. Rumus dan asumsi tertulis di halaman.
- Sawit, gandum, kedelai **tidak** diklaim terhubung ke data ini; tulis eksplisit.
- Satuan data (ribu USD) dicantumkan setelah diverifikasi.

## 5. Tes

Tes lama yang masih relevan tetap lolos. Tambahkan (tanpa jaringan, data uji kecil):

- Fungsi turunan: Δ1M, Δ3M, indeks base=100, drawdown, konversi IDR (termasuk kurs NULL).
- Pemilihan model default dari tabel metrik uji.
- Fungsi baca track record live: tidak memuat backtest; join realisasi benar; keadaan kosong tidak error.
- Filter tanpa intra-ASEAN mengurangi total sesuai baris `is_intra_asean=1`.
- Dekomposisi Fuels: bobot 50:50 dan sensitivitas menghasilkan hasil sesuai hitung-tangan.
- Smoke test: tiap halaman bisa dijalankan (Streamlit `AppTest` bila tersedia) tanpa exception pada cache uji dan pada keadaan kosong.

## 6. Di luar cakupan B3

Model dan evaluasi baru, perubahan pipeline, gaya visual (B4), verifikasi literatur.

## 7. Gerbang kerja

**Gerbang A — Audit app dan kontrak data.** Daftar tabel yang akan dibaca tiap halaman, kolom yang ada vs yang dibutuhkan, verifikasi satuan `aseanstats.csv`. Tulis `docs/b3-audit.md`. **Berhenti.**

**Gerbang B — Home dan Forecast.** Tes terkait, tangkapan layar atau keluaran run nyata. **Berhenti.**

**Gerbang C — Akurasi Model dan Risiko/Regime.** **Berhenti.**

**Gerbang D — ASEAN & Komoditas.** **Berhenti.**

**Gerbang E — Penutup.** Navigasi 5 halaman, pembersihan halaman lama (daftar apa yang dihapus), `docs/b3-selesai.md`.

## 8. Kriteria selesai

- [ ] 5 halaman berjalan dari tabel hasil B1/B2 tanpa melatih model.
- [ ] Setiap halaman menjawab pertanyaannya dan menampilkan umur data.
- [ ] Backtest dan live terpisah dengan label jelas; track record live kosong ditangani.
- [ ] Toggle tanpa intra-ASEAN dan dekomposisi Fuels bekerja dengan asumsi tertulis.
- [ ] `python -m pytest tests` lolos.
- [ ] Dashboard berjalan di mode Neon dan fallback CSV.
- [ ] Tidak ada secret di log, file, atau commit.

## 9. Output yang diharapkan dari AI

1. `docs/b3-audit.md`, `docs/b3-selesai.md`.
2. Di setiap gerbang: file yang diubah, perintah, **keluaran nyata**.
3. Daftar hal yang tidak cocok dengan brief beserta alasannya.

**Kalau ragu antara "menambah fitur" dan "menyatakan sesuatu yang belum dibuktikan", pilih tidak menyatakan.**
