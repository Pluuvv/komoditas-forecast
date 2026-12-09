# Brief Final komoditas-forecast (Stratum) — v2

Repo: https://github.com/Pluuvv/komoditas-forecast · 8 Desember 2026

Dokumen ini menggantikan Brief Final sebelumnya, Brief Konsep v2, dan HANDOVER. Kalau ada yang bertentangan, ikuti dokumen ini. Ini rencana: perubahan di bawah belum ada di repo.

Perubahan dari versi sebelumnya: bagian 2 diperbarui dengan hasil membaca kode repo (commit `e22ea2b`), bagian 4 dan 10 diperbarui, bagian 9 menaut ke berkas B1–B4, dan ditambah bagian 12 (aturan kerja bersama).

## 1. Konteks

- UAS Data Science (CRISP-DM) sekaligus portofolio untuk peran BI / Data Analyst.
- Syarat dosen: minimal 3 model, dipertanggungjawabkan dari karakteristik data dan jurnal.
- Stack: Python, Streamlit multi-page, Plotly, scikit-learn, statsmodels, lightgbm, Neon Postgres (fallback CSV), GitHub Actions.

## 2. Kondisi sekarang dan masalahnya

Repo saat ini (5 commit, 2–6 Des 2026): 5 komoditas harian dari yfinance (Gold, WTI, Copper, Natural Gas, Soybean Oil), forecast 14 hari kerja dengan 6 model (Naive, SARIMA, Prophet, RandomForest, XGBoost, LightGBM), klasifikasi arah harga harian dengan 5 model. Dashboard: Home + 4 halaman. Angka berasal dari cache 2 Des 2026.

Dipertahankan: anti-leakage beserta tesnya, rolling-origin CV, baseline Naive, pemisahan compute dan tampilan, fallback CSV.

Diperbaiki (setiap poin sudah dicek ke kode):
1. Classifier arah mendekati tebak koin (akurasi 0,48–0,53 di cache) tapi jadi headline.
2. MASE memakai skala selisih 1 langkah untuk horizon 14 langkah, jadi menyesatkan. Metrik juga hanya satu angka per model, tanpa per horizon.
3. CV hanya 5 fold × 14 hari.
4. Interval "95%" belum divalidasi; untuk model ML dihitung dari residual **in-sample**, jadi cenderung terlalu sempit.
5. `save_table` menjalankan `TRUNCATE` tiap run, riwayat forecast hilang.
6. Komoditas tidak nyambung dengan data ASEAN; total dagang terhitung dobel (4.870 baris intra-ASEAN tercatat dari dua sisi).
7. "SARIMA" di kode adalah ARIMA(1,1,1) tanpa musiman dan hanya memakai 500 observasi terakhir.
8. Tidak ada lapisan keputusan.

Temuan tambahan dari kode yang memengaruhi rencana:
- Kode fitur dan model ML dibangun untuk data harian (lag 5/10/20 hari, `day_of_week`, tanggal hari kerja). Untuk data bulanan dibuat modul baru berdampingan, bukan mengedit yang lama (B2).
- `tests/test_contracts.py` membaca cache Gold harian lama. Cache dan modul lama tidak dihapus sebelum B3.
- Importing `src.models.naive` menjalankan `src/models/__init__.py`, yang mengimpor semua model (xgboost, lightgbm, statsmodels). Dependensi penuh tetap dibutuhkan di workflow.
- `daily.yml` tidak punya blok `permissions: contents: write`, dan riwayat git tidak memuat satu pun commit bot. Penyebab cache berhenti di 2 Des **belum terbukti**: ini hipotesis yang dibuktikan lewat log tab Actions (B1 Gerbang A).
- `REDESIGN_BRIEF.md` tidak ada di repo. B4 menulis spesifikasi visual baru.

## 3. Persona

Analis Risiko Komoditas dan Treasury di perusahaan atau bank Indonesia. Pertanyaan utama: "Eksposur komoditas dan kurs kita bulan ini seberapa berisiko, dan ke mana arahnya?"

Prinsip: selalu bandingkan dengan baseline, tampilkan rentang, dan bilang jujur kalau model tidak lebih baik dari Naive.

## 4. Data

| Keranjang | Komoditas | ID FRED | Unit |
| --- | --- | --- | --- |
| Pendapatan | Batu bara Australia | PCOALAUUSDM | USD/ton |
| Pendapatan | Minyak sawit | PPOILUSDM | USD/ton |
| Pendapatan | Nikel | PNICKUSDM | USD/ton |
| Biaya | Brent | POILBREUSDM | USD/barel |
| Biaya | Gandum | PWHEAMTUSDM | USD/ton |
| Biaya | Kedelai | PSOYBUSDM | USD/ton |

- Bulanan, mulai Jan 2000 (±320 observasi). **Ketersediaan sejak 2000 dan observasi terakhir tiap seri belum dicek**; dicek saat ingest (B1 Gerbang A), tidak diasumsikan sama antar seri.
- USD/IDR (IDR=X, rata-rata bulanan) hanya konteks dan tampilan IDR, bukan prediktor.
- ASEAN: `data/aseanstats.csv`, 2008–2023, 59.924 baris, 10 negara pelapor, 4 kategori (Fuels, Metals, Minerals, Stone and Glass). Satuan `*_usd_thousand` terlihat wajar tetapi belum diverifikasi ke sumber luar.

## 5. Model

| Peran | Model | Dashboard | Notebook |
| --- | --- | --- | --- |
| Baseline | Naive | ya | ya |
| Inti 1 | ETS | ya | ya |
| Inti 2 | SARIMA musiman | ya | ya |
| Inti 3 | LightGBM (log-return) | ya | ya |
| Gabungan | Ensemble rata-rata 3 model inti | ya | ya |
| Pembanding | RandomForest, LSTM univariat | tidak | ya |

**3 model inti.** Naive dan ensemble tidak dihitung sebagai model inti. XGBoost dan Prophet dibuang (dari rencana baru; kode lamanya tetap sampai B3).

| Model | Alasan (buktikan di EDA) | Rujukan |
| --- | --- | --- |
| Naive | Harga mendekati random walk | Costa et al. (2021) |
| ETS | Sampel kecil, tren dan musiman, interval otomatis | Kahraman & Akay (2023); Siripirom & Tancharoen (2023) |
| SARIMA | Non-stasioner, autokorelasi, musiman | Uskono et al. (2023); Mahadesyawardani et al. (2024) |
| LightGBM | Hubungan non-linear pada lag | Oikonomou & Damigos (2025) |
| Ensemble | Tiap model unggul di kondisi berbeda | Oikonomou & Damigos (2025) |
| LSTM | Pembanding deep learning | Putri (2025); Brignoli et al. (2024) |

Kalau EDA tidak menunjukkan musiman, SARIMA diganti ARIMA dan dinamai ARIMA di mana pun. Dukungan literatur ETS paling lemah, alasan utamanya metodologis.

**Evaluasi:** rolling-origin bulanan dari 2015, horizon 1–6 bulan, metrik dilaporkan di 1, 3, 6. Metrik utama rasio MAE model / MAE Naive (mean ± std, win-rate). Interval dari residual out-of-sample, coverage aktual dicek sebelum diberi label 95%.

**Klasifikasi (tambahan):** regime volatilitas bulan t+1. "Tinggi" kalau std rolling 6 bulan log-return di atas median ekspanding (minimal 60 bulan). Notebook: DecisionTree, RandomForest, LogisticRegression, GradientBoosting. Dashboard: Logistic Regression dan baseline mayoritas. Ranking pakai AUC dan balanced accuracy.

**Uji EDA:** ADF/KPSS (stasioneritas), ACF dan dekomposisi (musiman), ARCH-LM (volatility clustering).

## 6. Dashboard (5 halaman)

1. **Home:** 6 kartu harga (Δ1M, Δ3M, badge regime), toggle USD/IDR, indeks base=100 (1Y/3Y/5Y/10Y/ALL), 4 kartu ringkasan modul.
2. **Forecast:** pilih komoditas, model, horizon; pita interval; expected change; tabel; default model dari hasil CV.
3. **Akurasi Model:** rasio vs Naive, coverage, track record live. Backtest ditampilkan terpisah dengan label jelas. Track record live bisa masih kosong saat demo.
4. **Risiko dan Regime:** regime, probabilitas, volatilitas, drawdown, harga IDR, koefisien Logistic Regression.
5. **ASEAN & Komoditas:** toggle tanpa intra-ASEAN, ekspor-impor, mitra, neraca, trade intensity. Dekomposisi harga vs volume hanya untuk Fuels (indeks Brent dan batu bara 50:50, sensitivitas 30:70 dan 70:30). Sawit, gandum, kedelai tidak diklaim terhubung ke data ini.

Setiap halaman menampilkan umur data per seri.

## 7. Pipeline

Job mingguan, hanya memproses seri yang punya observasi bulan baru. Forecast log append-only dengan kolom kind (live / backtest); realisasi digabung saat dibaca. Detail ada di B1.

## 8. Visual (dikerjakan terakhir)

Nama produk **Stratum**, tagline "Layers of data. Depth of insight." Gaya Finexy: shell #E9EAEC, kartu putih radius 20px, lime #B4F04B (garis tipis pakai #84CC16), hijau tua #0F5B2E, hitam #111111, nav pill horizontal lewat st.page_link. Emas hanya di logo. Visual only: fungsi dan angka tidak berubah. `REDESIGN_BRIEF.md` tidak ada di repo, jadi B4 menulis `docs/b4-visual-spec.md` baru.

## 9. Urutan eksekusi

| Brief | Berkas | Isi | Selesai kalau |
| --- | --- | --- | --- |
| B1 | `B1_Data_Pipeline_v3.md` | Data bulanan, pipeline, forecast log | 6 seri terisi, run ulang menambah 0 baris, tes lolos |
| B2 | `B2_Model_Evaluasi.md` | Model, evaluasi, backtest, regime volatilitas | Rasio dan coverage terhitung, tanpa leakage |
| B3 | `B3_Konten_Dashboard.md` | 5 halaman | Tiap halaman menjawab pertanyaannya |
| B4 | `B4_Visual.md` | Visual | Fungsi dan angka identik |

Satu per satu, diverifikasi dari hasil run nyata. Brief berikutnya dimulai setelah laporan penutup brief sebelumnya diterima.

## 10. Belum beres

- Penyebab data berhenti di 2 Des: buktikan lewat log tab Actions (B1 Gerbang A).
- Ketersediaan dan observasi terakhir tiap seri FRED (B1 Gerbang A).
- Satuan nilai di `aseanstats.csv` (B3 Gerbang A).
- Verifikasi semua rujukan di bagian 11 (tugas penulis laporan).
- Ambang yang diusulkan AI dan harus dicatat: lonjakan ekstrem (B1), kekuatan musiman dan coverage (B2).

## 11. Literatur

Buka dan cek tiap sumber sebelum dikutip; sebagian besar baru dibaca dari abstrak atau cuplikan.

| Topik | Sumber | Temuan |
| --- | --- | --- |
| Logam | Oikonomou & Damigos (2025), Mineral Economics 38(1): 37–49 | LightGBM unggul untuk nikel dan aluminium di 6 bulan; ensemble untuk tembaga dan seng |
| Logam, ETS | Kahraman & Akay (2023), Mineral Economics 36(3): 427–435 | Perbandingan metode exponential smoothing |
| Sawit | Siripirom & Tancharoen (2023) | Linear Regression mengungguli ARIMA, LSTM, LightGBM |
| Sawit | Putri (2025) | CNN-LSTM terbaik pada PPOILUSDM |
| Sawit | Uskono et al. (2023); Tardini & Suharjito (2024) | ARIMA masih layak |
| Batu bara | Mahadesyawardani et al. (2024) | ARIMA(1,2,1), MAPE 12,63% |
| Nikel | Irdayanti (2025), tesis | LSTM/GRU mengungguli model statistik |
| Gandum, kedelai | Studi arXiv 2026 (data USDA 1997–2025; cari judul dan penulis) | Foundation model teratas pada harga bulanan |
| Kedelai | Mello et al. (2024), Economies 12(11): 310 | Tinjauan peramalan |
| Jagung (pembanding) | Brignoli et al. (2024), Agricultural Economics | LSTM unggul pada futures harian |
| Minyak, Naive | Costa et al. (2021), Banco Central do Brasil | ML mengalahkan random walk di sebagian kasus; sedikit di luar 5 tahun |
| Volatilitas | Chung (2024), arXiv 2405.19849 | ML umumnya unggul dari GARCH untuk energi |

Akui di laporan: literatur sawit dan nikel sering memenangkan deep learning, jadi jangan klaim model dashboard paling unggul.

## 12. Aturan kerja bersama (berlaku di B1–B4)

1. Satu brief, satu gerbang pada satu waktu; berhenti dan laporkan keluaran nyata.
2. Tambah, jangan ubah: app lama, tes lama, dan cache lama tetap utuh sampai B3 menggantinya.
3. Jangan mengarang angka; kegagalan sumber atau jaringan dilaporkan apa adanya.
4. Tidak ada secret (connection string Neon, API key) di log, file, atau commit.
5. Ambang yang diusulkan AI dicatat beserta alasannya di dokumen gerbang.
6. Kalau ragu antara menyelesaikan brief dan tidak merusak yang lama, pilih tidak merusak.
