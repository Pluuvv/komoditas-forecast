# Dashboard Forecasting Harga Komoditas & Perdagangan ASEAN

Proyek Tugas Akhir Data Science (CRISP-DM) untuk **forecasting harga komoditas global**, **klasifikasi arah harga harian (Naik/Turun)**, serta **eksplorasi perdagangan mineral & batu bara 10 negara ASEAN**.

## Arsitektur Sistem

```text
yfinance (5 Komoditas + USD/IDR) ─┐
World Bank WITS / ASEAN Trade CSV ┤
                                  v
            Pipeline Python (src/ + pipeline/run_daily.py)
            1. Ingest     -> load_prices() & load_fx()
            2. Features   -> Lag, Rolling Mean/Std, RSI, MACD, Kurs USD/IDR (bebas leakage)
            3. Forecast   -> Naive, SARIMA, Prophet/Holt, RandomForest, XGBoost, LightGBM
            4. Evaluate   -> Chronological Rolling CV (MAE, RMSE, MAPE, MASE)
            5. Classifier -> Decision Tree, Random Forest, Logistic Regression, GB, XGBoost
                                  |
                                  v
            Local CSV Cache / Neon Postgres  <--- GitHub Actions (Cron Harian)
                                  |
                                  v
                       Streamlit Dashboard (app/)
```

## Struktur Repository

- `src/` — Modul inti (*single source of truth* dipakai oleh Notebook, Pipeline, dan Dashboard)
- `pipeline/test_tickers.py` — Verifikasi ketersediaan ticker `yfinance`
- `pipeline/run_daily.py` — Pipeline harian otomatis (ingest, evaluasi, forecast, klasifikasi, simpan hasil)
- `notebooks/EDA_dan_Modeling_Komoditas.ipynb` — Notebook EDA, visualisasi, & perbandingan model yang mengimpor langsung dari `src/`
- `app/Home.py` & `app/pages/` — Dashboard Streamlit multi-halaman (hanya membaca hasil cache/DB, tidak melatih model berat)
- `data/aseanstats.csv` — Dataset perdagangan bilateral Mineral & Batu Bara 10 negara ASEAN (2008–2023, 59.924 baris)
- `.github/workflows/daily.yml` — Otomatisasi cron harian di GitHub Actions

## Cara Menjalankan Lokal

```bash
pip install -r requirements.txt
python pipeline/test_tickers.py
python pipeline/run_daily.py
streamlit run app/Home.py
```

## Integrasi Neon Postgres
1. Salin `.env.example` menjadi `.env` (untuk lokal) atau `.streamlit/secrets.toml.example` menjadi `.streamlit/secrets.toml` (untuk Streamlit Community Cloud), lalu isi `DATABASE_URL` Neon Postgres Anda.
2. Untuk GitHub Actions, tambahkan `DATABASE_URL` di **Repository Settings → Secrets and variables → Actions**.
3. File `.env` dan `.streamlit/secrets.toml` sudah ada di `.gitignore` sehingga kredensial tidak ikut ter-push ke GitHub. Jika `DATABASE_URL` tidak diset, sistem otomatis menggunakan fallback `data/cache/*.csv`.
