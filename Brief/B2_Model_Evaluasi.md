# B2 — Model, Evaluasi, Backtest, Regime Volatilitas (Stratum / komoditas-forecast)

Repo: https://github.com/Pluuvv/komoditas-forecast
Brief ini bagian kedua dari 4 brief berurutan. **Kerjakan hanya B2.** Prasyarat: B1 selesai (6 seri bulanan, `data_freshness`, `forecast_log` append-only terisi Naive live). Konteks lengkap ada di `Brief_Final_komoditas-forecast.md` dan `docs/b1-selesai.md` (baca dulu).

## 1. Tujuan

Membangun 3 model inti pada data bulanan (ETS, SARIMA/ARIMA, LightGBM), ditambah Naive (baseline) dan Ensemble. Mengevaluasi lewat rolling-origin bulanan dengan metrik yang jujur (rasio MAE terhadap Naive, coverage interval), menulis hasil backtest ke `forecast_log` dengan `kind='backtest'`, dan membuat klasifikasi regime volatilitas bulan t+1.

B2 **tidak** mengubah halaman dashboard dan tidak mengubah gaya visual.

## 2. Temuan dari kode saat ini (hasil membaca repo, bukan asumsi)

Ini alasan B2 tidak boleh sekadar "ganti data":

1. `src/models/_ml_base.py` dan `src/features.py` dibangun untuk data **harian**: lag 1/2/3/5/10/20, rolling 5/20 hari, `day_of_week`, dan `future_business_dates` (hari kerja). Semua itu tidak bermakna di data bulanan.
2. `src/models/sarima.py` memakai `SARIMAX(order=(1,1,1), seasonal_order=(0,0,0,0))` dan hanya 500 observasi terakhir. Itu ARIMA(1,1,1), bukan SARIMA. Tidak ada musiman sama sekali.
3. `src/models/_ml_base.py` mengisi interval dari **residual in-sample** (120 titik terakhir) dengan lebar 1,96·σ·√h. Residual in-sample pada model pohon hampir pasti terlalu kecil, jadi interval "95%" kemungkinan under-cover. Belum pernah dicek.
4. `src/evaluate.py`: MASE memakai skala selisih 1 langkah, padahal horizon 14 langkah. Fold berupa 14 hari berurutan, dan forecast dievaluasi sebagai satu blok. Tidak ada metrik per horizon.
5. `src/classifier.py` memprediksi arah harga besok (`target_up`) dengan satu split 80/20. Hasil cache: akurasi 0,48 sampai 0,53, mendekati tebak koin.
6. `src/models/prophet_m.py`, `xgb.py`, `rf.py` ada di `MODEL_REGISTRY`. Prophet dan XGBoost dibuang dari rencana. RandomForest hanya pembanding notebook.
7. `tests/test_contracts.py` membaca `load_table("prices")` untuk **Gold harian** dari cache lama. Kalau cache lama atau modul harian dihapus, tes anti-leakage lama gagal.

## 3. Aturan utama (WAJIB)

1. **Kerjakan per gerbang (bagian 8). Berhenti di setiap gerbang dan laporkan hasil nyata.**
2. **Boleh disentuh:** modul baru untuk data bulanan (usul: `src/monthly/` berisi `features.py`, `models/`, `evaluate.py`, `regime.py`), `src/config.py` (tambah saja), `pipeline/` (file baru), `notebooks/` (notebook baru, jangan timpa yang lama), `tests/` (tambah), `docs/`.
3. **Tidak boleh disentuh:** `app/`, `data/aseanstats.csv`, dan semua yang dilarang di B1 kecuali `src/models/`, `src/evaluate*`, `src/classifier*`, `src/features*` yang sekarang **tidak diubah, hanya ditambah berdampingan**. Jangan edit file lama; buat modul bulanan baru.
4. **Jangan hapus apa pun yang masih dipakai app lama atau tes lama.** `MODEL_REGISTRY` lama, cache harian lama, dan tes anti-leakage lama tetap utuh. Penghapusan baru diputuskan di B3 setelah app lama diganti.
5. **Anti-leakage adalah syarat keras.** Setiap fitur untuk target pada waktu t hanya memakai data sampai t-1 (atau sampai origin). Tambahkan tes anti-leakage versi bulanan dengan pola yang sama seperti tes lama (ubah observasi terakhir, fitur sebelumnya harus identik).
6. **Jangan mengarang angka.** Semua rasio, coverage, dan hasil uji berasal dari run nyata. Kalau model tidak lebih baik dari Naive, laporkan apa adanya (prinsip persona).
7. Jangan menyimpan secret di log, file, atau commit.
8. Kalau ragu antara "tambah" dan "ubah yang sudah ada", pilih tambah.

## 4. Spesifikasi

### 4.1 Uji EDA (menentukan model, bukan hiasan)

Per seri, dari data bulanan hasil B1: ADF dan KPSS (stasioneritas level dan selisih), ACF/PACF, dekomposisi STL atau klasik (kekuatan musiman), ARCH-LM pada log-return (volatility clustering). Simpan hasil ke tabel (usul `eda_tests`) dan `docs/b2-eda.md`.

**Aturan keputusan, ditulis sebelum melihat hasil:** kalau kekuatan musiman rendah (usul ambang: Fs < 0,3, ambang final diusulkan AI dan dicatat) pada mayoritas seri, model kedua adalah **ARIMA**, bukan SARIMA, dan namanya di semua tempat harus jujur "ARIMA". Jangan menamai ARIMA sebagai SARIMA.

### 4.2 Model (kontrak seragam)

Fungsi: `forecast_monthly(model, series, horizon) -> DataFrame[target_date, yhat, lower, upper]`, `target_date` tanggal 1 tiap bulan, horizon 1–6. Tidak ada tanggal hari kerja.

- **Naive:** reuse perilaku `src/models/naive` (yhat, lower, upper), tanggal dibuat ulang bulanan di modul baru.
- **ETS:** statsmodels `ETSModel` atau `ExponentialSmoothing`. Pilih konfigurasi (error, trend, seasonal) lewat AICc **hanya dari data sampai origin**.
- **SARIMA/ARIMA:** pemilihan order terbatas (grid kecil, kriteria AICc, data sampai origin). Gunakan seluruh riwayat bulanan, bukan 500 observasi.
- **LightGBM (target log-return):** fitur lag log-return bulanan (usul 1, 2, 3, 6, 12), rolling mean/std 3 dan 6 bulan, bulan kalender. Forecast multi-langkah dengan strategi yang dicatat (rekursif atau direct per horizon) dan alasannya. USD/IDR **bukan prediktor**.
- **Ensemble:** rata-rata `yhat` dari 3 model inti. Interval ensemble dihitung dari residual out-of-sample ensemble sendiri, bukan rata-rata batas interval.
- **Pembanding notebook saja:** RandomForest dan LSTM univariat. Tidak masuk dashboard dan tidak ditulis ke `forecast_log` live.

### 4.3 Evaluasi

- Rolling-origin ekspansif bulanan, origin pertama Jan 2015 sampai origin terakhir yang masih punya realisasi untuk horizon 1.
- Horizon 1–6; metrik dilaporkan di 1, 3, 6.
- Metrik utama: **rasio MAE model / MAE Naive** pada origin dan horizon yang sama, dilaporkan mean ± std dan **win-rate** (proporsi origin di mana model lebih baik dari Naive). MASE lama tidak dipakai sebagai headline.
- Metrik pendukung: RMSE dan MAPE per horizon.
- Setiap fold dilatih ulang hanya dengan data sampai origin.

### 4.4 Interval dan coverage

- Interval dari distribusi **residual out-of-sample** fold sebelumnya (bukan in-sample). Metode dicatat di `interval_method`, level di `interval_level`.
- Hitung **coverage aktual** per model, seri, horizon. Interval hanya boleh diberi label "95%" kalau coverage aktual mendekati 95% (ambang diusulkan AI, dicatat). Kalau tidak, label diganti dengan coverage aktual (mis. "interval nominal 95%, coverage aktual 81%").

### 4.5 Backtest ke forecast log

Tulis hasil tiap origin ke `forecast_log` dengan `kind='backtest'`, `data_vintage` = origin fold, memakai fungsi append-dedup dari B1. Realisasi tetap tidak ditulis ke log (digabung saat dibaca). Tabel metrik ditulis append dengan `run_date` dan `data_vintage` (mekanisme dari B1).

### 4.6 Klasifikasi regime volatilitas

- Target: regime bulan t+1. **Tinggi** kalau std rolling 6 bulan log-return di atas **median ekspanding** (hanya data sampai t, minimal 60 bulan riwayat), selain itu **Rendah**.
- Fitur hanya dari data sampai t. Split kronologis (atau rolling-origin), tanpa shuffle.
- Notebook: DecisionTree, RandomForest, LogisticRegression, GradientBoosting. Dashboard (B3): LogisticRegression dan baseline mayoritas.
- Ranking pakai **AUC dan balanced accuracy**, bukan akurasi. Laporkan juga proporsi kelas.
- Simpan koefisien Logistic Regression (untuk halaman Risiko B3) dan probabilitas regime terbaru per seri.

## 5. Tes (tambahkan, jangan hapus tes lama)

Tes lama `tests/test_contracts.py` harus tetap lolos. Tambahkan, tanpa jaringan dan dengan data uji kecil:

- Anti-leakage bulanan: fitur LightGBM dan fitur regime identik pada baris sebelum perubahan observasi terakhir.
- Kontrak keluaran: kolom, panjang = horizon, `target_date` tanggal 1 dan = origin + h bulan, `lower <= yhat <= upper`.
- Rolling-origin tidak memakai data setelah origin (periksa indeks latih maksimum).
- Rasio MAE dan win-rate benar pada contoh kecil hitung-tangan.
- Coverage dihitung benar pada contoh kecil.
- Definisi regime: median ekspanding tidak melihat masa depan; minimal 60 bulan.
- Backtest ditulis append-dedup: jalan dua kali, kali kedua menambah 0 baris; default baca (`kind='live'`) tidak mengembalikan backtest.

## 6. Di luar cakupan B2

Halaman dashboard, penghapusan model/kode lama, dekomposisi ASEAN, gaya visual, dan verifikasi literatur (itu tugas penulis laporan; B2 hanya memakai rujukan yang sudah dicek).

## 7. Catatan metodologi yang harus jujur

- Literatur sawit dan nikel sering memenangkan deep learning. Jangan klaim model dashboard paling unggul.
- Kalau ensemble atau model inti tidak mengalahkan Naive di horizon tertentu, tampilkan itu. Itu hasil, bukan kegagalan.
- Dukungan literatur ETS paling lemah; alasannya metodologis (sampel kecil, interval otomatis). Tulis begitu.

## 8. Gerbang kerja

**Gerbang A — EDA dan keputusan model.** Uji 4.1 pada data nyata dari B1, `docs/b2-eda.md`, keputusan SARIMA vs ARIMA dengan bukti. **Berhenti dan laporkan.**

**Gerbang B — Model dan kontrak.** Implementasi 4.2 dengan tes kontrak dan anti-leakage. Tunjukkan forecast nyata satu seri. **Berhenti.**

**Gerbang C — Evaluasi, interval, backtest.** 4.3–4.5, tabel rasio MAE, win-rate, coverage per seri dan horizon. Bukti idempotensi backtest. **Berhenti.**

**Gerbang D — Regime.** 4.6, metrik AUC dan balanced accuracy, baseline mayoritas. **Berhenti.**

**Gerbang E — Notebook dan penutup.** Notebook baru (EDA, model, pembanding RandomForest dan LSTM), `docs/b2-selesai.md` berisi yang berubah dan yang sengaja tidak disentuh.

## 9. Kriteria selesai

- [ ] Uji EDA tersimpan dan keputusan SARIMA/ARIMA berdasar data.
- [ ] 3 model inti + Naive + Ensemble menghasilkan forecast bulanan 1–6 dengan kontrak seragam.
- [ ] Rasio MAE (mean ± std, win-rate) dan coverage aktual terhitung per seri dan horizon dari run nyata.
- [ ] Backtest tersimpan di `forecast_log` dengan `kind='backtest'`, run ulang menambah 0 baris.
- [ ] Regime volatilitas terevaluasi (AUC, balanced accuracy, baseline mayoritas).
- [ ] `python -m pytest tests` lolos, termasuk tes anti-leakage lama dan baru.
- [ ] `git diff` tidak menyentuh `app/`, `data/aseanstats.csv`, dan tidak mengubah isi file lama di `src/models/`, `src/evaluate.py`, `src/classifier.py`, `src/features.py`.
- [ ] Tidak ada secret di log, file, atau commit.

## 10. Output yang diharapkan dari AI

1. `docs/b2-eda.md` dan `docs/b2-selesai.md`.
2. Di setiap gerbang: ringkasan file, perintah, dan **keluaran nyata**.
3. Daftar hal yang tidak bisa dikerjakan atau tidak cocok dengan brief beserta alasannya.

**Kalau ragu antara "menyelesaikan B2" dan "tidak merusak app lama atau tes lama", pilih tidak merusak.**
