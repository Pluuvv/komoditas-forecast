# B1 — Data dan Pipeline (Stratum / komoditas-forecast) — v3

Repo: https://github.com/Pluuvv/komoditas-forecast
Brief ini bagian pertama dari 4 brief berurutan (B1 Data & Pipeline, B2 Model & Evaluasi, B3 Konten Dashboard, B4 Visual). **Kerjakan hanya B1.** Konteks lengkap ada di `Brief_Final_komoditas-forecast_v2.md` (baca dulu).

Perubahan dari v2: ditambah bagian 2A (fakta kode yang sudah dicek), aturan nama berkas baru, kebijakan revisi, tabel metrik baru (bukan mengubah yang lama), cara tes mode Neon, syarat workflow (permissions, concurrency), dan butir Gerbang A yang lebih tajam.

## 1. Tujuan

Mengganti sumber data dari 5 komoditas harian (yfinance) menjadi **6 komoditas bulanan dari sumber resmi**, menambah **pengecekan kesegaran data per seri**, dan membuat **forecast log yang append-only** supaya riwayat forecast tidak lagi hilang.

B1 **tidak** membuat model baru, tidak mengubah halaman dashboard, dan tidak mengubah gaya visual.

## 2. Aturan utama (WAJIB)

1. **Kerjakan per gerbang (bagian 8). Berhenti di setiap gerbang dan laporkan hasil nyata, jangan lanjut sendiri.**
2. **Boleh disentuh:** `src/config.py` (tambah saja), `src/data*` dan `src/db*` (berkas baru boleh, mis. `src/data_monthly.py`, `src/db_log.py`; `src/data.py` dan `src/db.py` hanya ditambah fungsi), `pipeline/` (berkas baru), `.github/workflows/`, `tests/` (tambah tes), `docs/`, dan `requirements.txt` (hanya menambah dependensi, tidak menghapus).
3. **Tidak boleh disentuh:** `app/`, `src/models/`, `src/evaluate*`, `src/classifier*`, `src/features*`, `notebooks/`, `data/aseanstats.csv`. Kalau perubahan di area ini terasa perlu, **catat di laporan dan tanya**, jangan ubah.
4. **Jangan hapus atau timpa apa pun yang masih dipakai app lama atau tes lama.** Ini termasuk `COMMODITIES` di `src/config.py`, tabel lama (`prices`, `fx_usdidr`, `forecasts`, `metrics`, `clf_metrics`, `feature_importance`), dan berkas `data/cache/*.csv` lama. `tests/test_contracts.py` membaca cache Gold harian; kalau cache itu berubah, tes lama gagal. Pipeline harian lama (`pipeline/run_daily.py`) tidak dihapus.
5. **Jangan mengarang angka.** Setiap klaim (seri tersedia sejak kapan, observasi terakhir, jumlah baris) harus berasal dari data yang benar-benar diunduh. Kalau jaringan atau sumber gagal, laporkan apa adanya.
6. Jangan mencetak atau menyimpan secret (`DATABASE_URL`, API key) di log, file, atau commit.
7. Kalau ragu antara "tambah" dan "ubah yang sudah ada", pilih tambah.

## 2A. Fakta kode yang sudah dicek (commit `e22ea2b`)

Ini bukan asumsi; Gerbang A memverifikasi ulang terhadap repo terbaru.

- `src/db.py::save_table(table, df)`: menulis CSV ke `data/cache/<table>.csv` dulu, lalu bila `DATABASE_URL` ada menjalankan `CREATE TABLE IF NOT EXISTS` (dari `SCHEMA_SQL`) dan **`TRUNCATE TABLE`** lalu `INSERT`. Itulah satu-satunya tempat TRUNCATE.
- `src/db.py::load_table(table)`: baca dari Neon; kalau kosong atau error, jatuh ke CSV. Ia hanya mengubah kolom bernama `date` menjadi datetime dan mengganti nama kolom `mae/rmse/mape/mase` serta `precision_score`. Tabel baru memakai `obs_date` dan `target_date`, jadi konversi tanggalnya harus ditangani di fungsi baru.
- Perilaku fallback: kalau Neon aktif tetapi tabel baru masih kosong, `load_table` diam-diam membaca CSV. Fungsi baru harus mendefinisikan perilaku ini secara eksplisit (sumber tunggal per tabel, atau penggabungan dengan dedup) dan mengujinya.
- `src/models/naive.py::fit_predict(series, horizon, fx_df)`: masukan DataFrame berkolom `date`, `close`; keluaran `date` (hari kerja), `yhat`, `lower`, `upper`. Sigma dari 60 selisih terakhir (pada data bulanan berarti 60 bulan), lebar = 1,96·σ·√langkah, `lower` dipotong di 0. Pipeline memetakan `value` → `close` dan membuang `date`.
- `import src.models.naive` menjalankan `src/models/__init__.py`, yang mengimpor semua model, termasuk `xgboost` dan `lightgbm` di tingkat modul (Prophet diimpor di dalam fungsi). Jadi workflow dan lingkungan tes butuh dependensi penuh. Jangan ubah `__init__.py`.
- `src/data.py` mengimpor `yfinance` di tingkat modul. Berkas ingest baru untuk FRED sebaiknya tidak bergantung padanya; IDR memakai `yfinance` lewat fungsi yang sudah ada atau yang baru, dengan penanganan gagal-lunak.
- `daily.yml`: cron `0 1 * * 1-5`, menjalankan `pipeline/run_daily.py`, lalu `git add data/cache/*.csv`, commit, `git push`. **Tidak ada blok `permissions:`.** Riwayat git hanya berisi 5 commit manual (2–6 Des); tidak ada commit bot.
- Tes lama memakai `unittest` (dijalankan lewat `python -m pytest tests`) dan membutuhkan cache lama serta dependensi model.

## 3. Spesifikasi data

### 3.1 Enam seri

| Komoditas | Keranjang | ID FRED (IMF) | Unit |
| --- | --- | --- | --- |
| Batu bara Australia | Pendapatan | `PCOALAUUSDM` | USD/ton |
| Minyak sawit | Pendapatan | `PPOILUSDM` | USD/ton |
| Nikel | Pendapatan | `PNICKUSDM` | USD/ton |
| Minyak Brent | Biaya | `POILBREUSDM` | USD/barel |
| Gandum | Biaya | `PWHEAMTUSDM` | USD/ton |
| Kedelai | Biaya | `PSOYBUSDM` | USD/ton |

- Rentang: mulai **Januari 2000** sampai observasi terakhir tiap seri.
- ID di atas diperkirakan ada di FRED, tapi **ketersediaan sejak 2000 untuk batu bara, Brent, dan gandum belum dicek**, dan **tanggal observasi terakhir tiap seri berbeda**. Ini bagian audit di Gerbang A. Satuan dibaca dari metadata/judul seri bila tersedia, bukan hanya dari tabel ini.
- USD/IDR: `IDR=X` dari yfinance, dirata-rata per bulan. Fungsinya konteks dan tampilan harga IDR, **bukan prediktor**. Kalau yfinance gagal, simpan NULL dan tandai, jangan gagalkan seluruh pipeline.
- Sumber utama: endpoint CSV publik FRED (`https://fred.stlouisfed.org/graph/fredgraph.csv?id=<ID>`, tanpa API key). Parser harus menerima nama kolom tanggal `observation_date` atau `DATE`, dan nilai kosong `.`, dengan timeout dan percobaan ulang terbatas. Cadangan: World Bank Pink Sheet (URL file berganti tiap rilis, jangan jadi jalur utama). Pilih jalur yang benar-benar bekerja di environment ini dan catat alasannya. Kalau domain FRED tidak bisa diakses dari environment, laporkan apa adanya (jangan beralih diam-diam ke sumber lain).

### 3.2 Skema tabel harga (format long)

Tabel baru `commodity_prices_monthly` (nama final boleh disesuaikan, dicatat di audit). Kolom minimal: `series_id`, `commodity` (nama internal yang stabil), `basket`, `obs_date` (hari pertama bulan), `value`, `unit`, `source`, `retrieved_at`. Kunci unik: (`series_id`, `obs_date`). Tulis tabel baru, jangan menimpa tabel harga lama.

USD/IDR bulanan di tabel terpisah (mis. `fx_usdidr_monthly`): `obs_date`, `fx_mean`, `n_days`, `source`, `retrieved_at`, `is_missing`.

### 3.3 Validasi saat ingest (gagal keras atau flag, bukan koreksi diam-diam)

- Tidak ada tanggal ganda; tanggal urut dan berselang satu bulan (celah dilaporkan).
- Nilai harus numerik dan > 0 (nikel dan lainnya).
- Lonjakan ekstrem bulan-ke-bulan diberi flag, **tidak diubah**. Ambang diusulkan AI berdasarkan distribusi nyata (mis. |log-return| di atas persentil tinggi) dan dicatat di audit.
- **Revisi sumber:** kalau nilai bulan yang sudah tersimpan berubah, nilai di tabel harga diperbarui ke nilai sumber **dan** perubahan dicatat di tabel `price_revisions` (`series_id`, `obs_date`, `old_value`, `new_value`, `detected_at`). Revisi dilaporkan di ringkasan run. Tabel `forecast_log` tidak pernah disentuh oleh revisi.

### 3.4 Kesegaran data

Tabel `data_freshness` per seri: `series_id`, `last_obs_date`, `retrieved_at`, `n_obs`, `age_days` (= hari antara `retrieved_at` dan `last_obs_date`). Pipeline membaca observasi terakhir **tiap seri**, tidak mengasumsikan semuanya sama. Ini dipakai B3 untuk menampilkan umur data. Tabel ini boleh di-upsert (satu baris terkini per seri); riwayat kesegaran tidak diwajibkan.

## 4. Forecast log append-only

Tabel `forecast_log`, **tidak pernah di-UPDATE, DELETE, atau TRUNCATE** (di kode, di SQL, maupun di CSV).

Kolom minimal: `kind` (`live` atau `backtest`), `data_vintage` (observasi terakhir yang dipakai saat forecast dibuat), `run_date`, `series_id`, `model`, `horizon` (bulan), `target_date`, `yhat`, `lower`, `upper`, `interval_method`, `interval_level`. Kunci unik: (`kind`, `data_vintage`, `series_id`, `model`, `horizon`) dengan perilaku **abaikan jika sudah ada** (`ON CONFLICT DO NOTHING` di Postgres), supaya menjalankan ulang tidak menggandakan baris.

- `live` = forecast yang dibuat sebelum realisasinya tersedia. `backtest` = hasil CV historis (diisi di B2, `data_vintage` = origin fold). **B1 hanya menulis `live`.** Fungsi baca wajib menerima filter `kind`, default `live`, supaya backtest tidak pernah tampil sebagai track record live.
- `data_vintage` dihitung **per seri**. `target_date` = `data_vintage` + `horizon` bulan (tanggal 1).
- `interval_method` untuk Naive diisi nama metode yang jelas (mis. `naive_rw_sigma60`), `interval_level` = 0,95 sebagai nilai **nominal**; validasi coverage dilakukan di B2.
- `src/models/naive` menghasilkan tanggal **hari kerja harian**, jadi pipeline hanya memakai `yhat`, `lower`, `upper` darinya dan **membuang kolom `date`**. Jangan ubah file modelnya.
- **Realisasi tidak ditulis ke log.** Realisasi diperoleh dengan menggabungkan `target_date` ke tabel harga saat dibaca (view atau fungsi baca). Dengan begitu log benar-benar append-only.
- **Tabel metrik baru**, bukan mengubah yang lama: buat `metrics_monthly` dengan `run_date` dan `data_vintage`, mode append dengan dedup. Tabel `metrics` lama tetap dengan perilaku TRUNCATE supaya app lama tidak rusak. (Isi metrik dihasilkan di B2; B1 hanya menyiapkan skema dan mekanisme simpan.)
- Fungsi simpan baru di `src/db*` mendapat mode **append dengan dedup** (kunci unik dikirim sebagai argumen). `save_table` lama tetap ada dengan perilaku TRUNCATE untuk tabel lama.
- Fallback CSV harus berperilaku sama (append, dedup berdasarkan kunci unik). Penulisan CSV dilakukan atomik (tulis ke berkas sementara, lalu ganti), supaya run yang terputus tidak merusak log.
- B1 **tidak membuat forecast model baru**. Untuk membuktikan log bekerja, isi dengan forecast **Naive** dari model yang sudah ada, horizon 1–6.

## 5. Pipeline bulanan

Entry point baru (mis. `pipeline/run_monthly.py`), **idempoten**:

1. Unduh enam seri dan USD/IDR, validasi (3.3), simpan tabel harga, `price_revisions`, dan `data_freshness`.
2. Untuk tiap seri, cek apakah `forecast_log` sudah punya baris `live` untuk observasi terakhirnya (`data_vintage`). Patokannya isi log, **bukan** tabel harga, supaya run yang gagal setelah menyimpan harga masih bisa disusul. Kalau semua sudah ada, keluar tanpa menulis forecast dan catat "tidak ada data baru".
3. Untuk seri yang belum ada, buat forecast Naive 1–6 bulan dan tambahkan ke `forecast_log`.
4. Cetak ringkasan: seri mana yang ikut update, observasi terakhir tiap seri, jumlah baris ditambahkan, revisi yang terdeteksi, status USD/IDR.

Kegagalan satu seri tidak membatalkan seri lain; seri yang gagal dilaporkan dan keluar dengan kode non-nol di akhir bila ada kegagalan yang tidak diharapkan.

Workflow GitHub Actions baru: jadwal **mingguan** (mis. Senin 01:00 UTC) menjalankan entry point di atas. Syarat teknis workflow:
- blok `permissions: contents: write` (diperlukan agar commit cache bisa dipush);
- `concurrency` agar dua run tidak bertabrakan;
- instal `requirements.txt` penuh (lihat 2A, import model);
- commit hanya `data/cache/*.csv` yang berubah; push dengan penanganan konflik sederhana (`git pull --rebase` sebelum push);
- `DATABASE_URL` dari secret, tidak dicetak.

Workflow harian lama: hapus jadwal cron-nya (jadikan `workflow_dispatch` saja) supaya tidak membuang run, tapi **jangan hapus filenya**. Jelaskan perubahan ini di laporan.

## 6. Tes (tambahkan, jangan hapus tes lama)

Tes lama di `tests/test_contracts.py`, termasuk anti-leakage, **harus tetap lolos** (catat hasil baseline sebelum mengubah apa pun, Gerbang A). Tambahkan tes untuk:

- Skema tabel harga dan kunci unik.
- Validasi data (tanggal ganda, nilai ≤ 0, celah bulan, lonjakan terflag tidak diubah).
- Revisi sumber: nilai berubah → tabel diperbarui dan `price_revisions` terisi; log forecast tidak berubah.
- **Idempotensi:** menjalankan ingest + log dua kali berturut-turut menambah 0 baris di kali kedua.
- **Append-only:** log tidak kehilangan baris setelah run baru; bulan baru (disimulasikan dengan data uji) menambah baris tanpa mengubah yang lama.
- Baca default tidak mengembalikan baris `backtest`; `target_date` bulanan benar (tanggal 1, = `data_vintage` + horizon).
- Penggabungan realisasi memakai `target_date` dengan benar, dan baris tanpa realisasi tetap muncul dengan realisasi kosong.
- Fallback CSV dan mode Neon: tes CSV memakai direktori sementara. Untuk Neon, tes memakai koneksi tiruan yang memeriksa SQL yang dikirim (tidak ada `TRUNCATE`/`DELETE`/`UPDATE` untuk `forecast_log`, ada `ON CONFLICT DO NOTHING`); bila `DATABASE_URL` uji tersedia, tambahkan tes integrasi yang dilewati otomatis saat tidak ada.
- Tes memakai data uji kecil, **tidak bergantung pada jaringan**. Tes tidak boleh menulis ke `data/cache/` yang asli.

## 7. Di luar cakupan B1

Model baru, perhitungan rasio MAE vs Naive, coverage interval, klasifikasi regime volatilitas, perubahan halaman dashboard, dekomposisi ASEAN, dan gaya visual. Semua itu B2 sampai B4.

## 8. Gerbang kerja

**Gerbang A — Audit (tidak mengubah kode).** Tulis `docs/b1-audit.md` berisi:
- Hasil membaca kode nyata (verifikasi ulang bagian 2A terhadap repo terbaru): bagaimana `src/db` menyimpan data dan di mana TRUNCATE terjadi, isi `src/config.py`, bagaimana workflow harian berjalan.
- Hasil `python -m pytest tests` **sebelum** perubahan apa pun (baseline).
- Hasil unduh nyata enam seri: jumlah observasi, **tanggal pertama dan terakhir tiap seri**, apakah ada data sejak Jan 2000, celah, dan unit yang terlihat. Catat jalur sumber yang dipilih dan alasannya.
- Penyebab cache CSV berhenti di 2 Des 2026, sebagai temuan dengan bukti, bukan tebakan. Neon bukan penjelasannya: `save_table` menulis CSV lebih dulu dan workflow meng-commit `data/cache`. Riwayat git per 8 Des tidak memuat commit bot, jadi periksa tab Actions: apakah workflow pernah terjadwal/berjalan, status tiap run, dan bila gagal, pesan error di langkah mana. Periksa hipotesis berikut dan nyatakan terbukti, tidak terbukti, atau tidak bisa diperiksa: (a) push ditolak karena `GITHUB_TOKEN` tanpa izin tulis, (b) instalasi dependensi gagal, (c) workflow tidak aktif atau tidak berjalan sesuai jadwal, (d) pipeline gagal di tengah. Kalau tab Actions tidak bisa diakses dari environment, katakan itu dan minta pemilik repo menempelkan log.
- Daftar asumsi di brief ini yang ternyata tidak cocok dengan kode.
**Berhenti dan laporkan.**

**Gerbang B — Ingest dan kesegaran.** Implementasi 3.1–3.4 dan tes terkait. Laporkan keluaran run nyata dan hasil tes. **Berhenti.**

**Gerbang C — Forecast log dan pipeline.** Implementasi bagian 4–5 dan tes. Bukti: jalankan pipeline dua kali dan tunjukkan run kedua menambah 0 baris. **Berhenti.**

**Gerbang D — Workflow dan penutup.** Workflow mingguan, penyesuaian workflow harian, `docs/b1-selesai.md` berisi apa yang berubah dan apa yang sengaja tidak disentuh.

## 9. Kriteria selesai

- [ ] Enam seri bulanan tersimpan sejak Jan 2000 (atau sejak tersedia, dengan alasan tercatat), plus USD/IDR bulanan.
- [ ] `data_freshness` mencatat observasi terakhir tiap seri.
- [ ] `forecast_log` berisi forecast Naive 1–6 bulan, tidak pernah di-TRUNCATE/UPDATE/DELETE.
- [ ] Menjalankan pipeline dua kali berturut-turut: run kedua menambah 0 baris dan mencetak "tidak ada data baru".
- [ ] Mode Neon dan fallback CSV sama-sama lolos tes append dan dedup.
- [ ] `python -m pytest tests` lolos, termasuk tes anti-leakage lama; hasilnya sama atau lebih baik dari baseline Gerbang A.
- [ ] `git diff` tidak menyentuh `app/`, `src/models/`, `src/evaluate*`, `src/classifier*`, `src/features*`, `notebooks/`, `data/aseanstats.csv`, dan tidak mengubah/menghapus `data/cache/*.csv` lama.
- [ ] Workflow mingguan punya `permissions: contents: write` dan `concurrency`; workflow harian hanya `workflow_dispatch`.
- [ ] Tidak ada secret di log, file, atau commit.

## 10. Output yang diharapkan dari AI

1. `docs/b1-audit.md` (Gerbang A) dan `docs/b1-selesai.md` (Gerbang D).
2. Perubahan hanya di area yang diizinkan (bagian 2).
3. Di setiap gerbang: ringkasan singkat file yang diubah, perintah yang dijalankan, dan **keluaran nyata** (bukan klaim "sudah berhasil").
4. Daftar hal yang tidak bisa dikerjakan atau tidak cocok dengan brief, beserta alasannya.

**Kalau ragu antara "menyelesaikan B1" dan "tidak merusak app lama", pilih tidak merusak app lama.**
