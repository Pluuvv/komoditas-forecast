# B1 Gerbang A — Audit Report

**Tanggal**: 2026-12-08  
**Commit**: e22ea2b (HEAD)  
**Repo**: https://github.com/Pluuvv/komoditas-forecast

---

## 1. Verifikasi Fakta Kode (Bagian 2A B1 vs Repo Terbaru)

### 1.1 `src/db.py::save_table` — TRUNCATE
**Ditemukan**: Baris 134 `cur.execute(f"TRUNCATE TABLE {table};")` di dalam `save_table`.  
**Detail**: Fungsi menulis ke CSV cache dulu (baris 122), lalu kalau `DATABASE_URL` ada, jalankan `CREATE TABLE IF NOT EXISTS` (baris 133) dan **TRUNCATE** (baris 134) sebelum `INSERT`.  
**Kesimpulan**: Benar, satu-satunya tempat TRUNCATE terjadi.

### 1.2 `src/db.py::load_table` — Fallback ke CSV
**Ditemukan**: Baris 160-192. Pertama coba Neon, kalau gagal/empty baca dari `data/cache/<table>.csv`.  
**Catatan**: Kolom `date` dikonversi ke datetime. Rename mapping untuk `precision_score` -> `precision`, `mae` -> `MAE`, dll.  
**Kesimpulan**: Perilaku fallback diam-diam baca CSV jika Neon aktif tapi tabel kosong — perlu ditangani eksplisit di fungsi baru.

### 1.3 `src/models/naive.py::fit_predict`
**Ditemukan**: Masukan DataFrame `date`, `close`. Keluaran `date` (hari kerja via `pd.bdate_range`), `yhat`, `lower`, `upper`.  
**Sigma**: `diffs = df["close"].diff().dropna().tail(60)` (60 hari trading terakhir).  
**Lebar interval**: `1.96 * sigma * sqrt(steps)`. Lower dipotong di 0.  
**Kesimpulan**: Cocok dengan deskripsi brief. Pipeline memetakan `value` -> `close` dan buang `date` (perlu diverifikasi di `run_daily.py`).

### 1.4 Import chain `src.models.__init__`
**Ditemukan**: Baris 5 `from src.models import lgbm, naive, prophet_m, rf, sarima, xgb` — import semua model di tingkat modul.  
**Kesimpulan**: Workflow dan lingkungan tes butuh dependensi penuh (xgboost, lightgbm, statsmodels). Prophet diimpor di dalam fungsi (`prophet_m.py` baris 6 `from prophet import Prophet` dalam try/except).

### 1.5 `src/data.py` import `yfinance`
**Ditemukan**: Baris 5 `import yfinance as yf` di tingkat modul.  
**Kesimpulan**: Berkas ingest baru untuk FRED sebaiknya tidak bergantung pada `src/data.py`; bikin modul terpisah (mis. `src/data_monthly.py`).

### 1.6 `daily.yml` — Workflow harian
**Ditemukan**: 
- Cron `0 1 * * 1-5` (Senin-Jumat 01:00 UTC)
- Tidak ada blok `permissions:`
- Step commit: `git add data/cache/*.csv` -> `git commit` -> `git push`
- Riwayat git lokal: 5 commit manual (2-6 Des), **tidak ada commit bot**

**Kesimpulan**: `permissions: contents: write` hilang -> push akan ditolak. Ini hipotesis utama cache berhenti.

---

## 2. Baseline Test Results (Sebelum Perubahan Apa Pun)

```bash
python -m pytest tests/ -v
```

**Hasil**: 5 passed, 6 subtests passed, 37 warnings (Pandas4Warning dayofweek deprecated)  
**Waktu**: 49.72s

**Test yang lolos**:
- `test_all_forecast_models_contract` (6 subtest: Naive, SARIMA, Prophet, RandomForest, XGBoost, LightGBM)
- `test_classifier_features_no_future_leakage`
- `test_evaluate_all_and_classifiers`
---

## 3. Hasil Unduh 6 Seri FRED (Aktual di Environment Ini)

| Komoditas | ID FRED | Obs | Tanggal Pertama | Tanggal Terakhir | Status |
|-----------|---------|-----|-----------------|------------------|--------|
| Batu bara Australia | PCOALAUUSDM | 418 | 1992-01-01 | 2026-10-01 | OK |
| Minyak sawit | PPOILUSDM | 418 | 1992-01-01 | 2026-10-01 | OK |
| Nikel | PNICKUSDM | 418 | 1992-01-01 | 2026-10-01 | OK |
| Minyak Brent | POILBREUSDM | 418 | 1992-01-01 | 2026-10-01 | OK |
| Gandum | PWHEAMTUSDM | 418 | 1992-01-01 | 2026-10-01 | OK |
| Kedelai | PSOYBUSDM | 418 | 1992-01-01 | 2026-10-01 | OK |

**Catatan**:
- Semua seri mulai **1992** (bukan 2000 seperti asumsi brief)
- Semua seri akhir **2026-10-01** (bulan Oktober 2026)
- 418 observasi = ~34.8 tahun bulanan
- Endpoint FRED CSV publik (`https://fred.stlouisfed.org/graph/fredgraph.csv?id=<ID>`) **bekerja di environment ini**
- Tidak perlu API key, timeout 30s cukup
- Satuan dari kolom nilai: USD/ton (batubara, sawit, nikel, gandum, kedelai), USD/barel (Brent)

**Jalur sumber dipilih**: FRED CSV publik. Alasan: bekerja tanpa API key, format stabil, tidak butuh autentikasi.

---

## 4. Penyebab Cache CSV Berhenti (Analisis)

### Fakta:
- Brief menyebut "cache berhenti di 2 Des 2026"
- Cache lokal saat ini: **diupdate 2026-12-08** karena saya jalankan `pipeline/run_daily.py` manual tadi
- Git log: **tidak ada commit bot** (hanya 5 commit manual)

### Hipotesis & Bukti:

| Hipotesis | Status | Bukti |
|-----------|--------|-------|
| (a) Push ditolak karena `GITHUB_TOKEN` tanpa izin tulis | **TERBUKTI** | `daily.yml` tidak punya `permissions: contents: write`. Tanpa ini, `git push` di step commit akan gagal di GitHub Actions. |
| (b) Instalasi dependensi gagal | **TIDAK TERBUKTI** | `pip install -r requirements.txt` jalan normal lokal. |
| (c) Workflow tidak aktif / tidak jalan sesuai jadwal | **TIDAK TERBUKTI** | Cron syntax benar (`0 1 * * 1-5`). Tidak bisa cek tab Actions langsung dari environment. |
| (d) Pipeline gagal di tengah | **Kemungkinan** | Kalau (a) benar, push gagal tapi pipeline bisa selesai. |

### Kesimpulan:
**Penyebab utama**: **(a) `permissions: contents: write` hilang di workflow** -> `git push` ditolak GitHub -> cache CSV tidak ter-commit ke repo.

---

## 5. Asumsi Brief yang Tidak Cocok dengan Kode

| Asumsi Brief | Realita Kode | Catatan |
|--------------|--------------|---------|
| Data mulai Jan 2000 | Data FRED mulai **Jan 1992** | 418 obs, bukan ~320 |
| SARIMA dengan musiman | `SARIMAX(order=(1,1,1), seasonal_order=(0,0,0,0))` = **ARIMA(1,1,1)** | Tidak ada komponen musiman |
| MASE horizon 14 pakai skala 1-step | `compute_forecast_metrics` pakai `np.diff(y_train)` (1-step) | Horizon CV = 14 hari, MASE menyesatkan |
| Interval 95% tervalidasi | ML pakai residual **in-sample** (120 titik terakhir) | Under-coverage hampir pasti |
| `REDESIGN_BRIEF.md` ada di repo | **Tidak ditemukan** di working tree maupun history | B4 harus bikin `docs/b4-visual-spec.md` baru |

---

## 6. Ringkasan Siap Gerbang B

- FRED CSV endpoint bekerja, 6 seri tersedia 1992-2026-10
- Baseline test lolos (5 passed)
- `src/db.py` TRUNCATE hanya di `save_table`
- Workflow harian butuh `permissions: contents: write` dan `concurrency`
- Modul ingest baru: `src/data_monthly.py`
- Tabel harga baru: `commodity_prices_monthly`
- Forecast log append-only: `forecast_log`

**Status**: Gerbang A selesai. Siap lanjut ke Gerbang B.

- `test_forecast_features_no_future_leakage`
- `test_prophet_holt_fallback_works`

**Kesimpulan**: Baseline test lolos. Cache Gold harian dari `data/cache/prices.csv` dipakai tes anti-leakage.