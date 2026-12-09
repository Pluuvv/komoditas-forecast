# B1 — Selesai

**Status**: Semua kriteria B1 terpenuhi.

## Ringkasan Perubahan
1. **Ingest Bulanan**: Dibuat `src/data_monthly.py` untuk mengunduh 6 seri komoditas dari FRED (PCOALAUUSDM, PPOILUSDM, PNICKUSDM, POILBREUSDM, PWHEAMTUSDM, PSOYBUSDM) dan USD/IDR bulanan dari yfinance.
2. **Database**: Dibuat `src/db_monthly.py` untuk mendukung skema tabel bulanan (`commodity_prices_monthly`, `forecast_log`, dll) dengan perilaku `append-dedup` (lokal CSV) dan `ON CONFLICT` (Neon).
3. **Pipeline Bulanan**: Dibuat `pipeline/run_monthly.py` yang idempoten (mendukung pengecekan `forecast_log` untuk mencegah duplikasi).
4. **Verifikasi**: `pipeline/test_tickers_monthly.py` memverifikasi 6 seri data bulanan.
5. **Tes**: Menambahkan tes unit bulanan di `tests/test_contracts.py` (validasi data, spike flagging, revision detection, dan `forecast_log` append).
6. **Workflow**: Dibuat `.github/workflows/monthly.yml` (cron Senin 01:00 UTC, permissions write, concurrency). `daily.yml` diubah: schedule cron dihapus, hanya `workflow_dispatch`.

## Apa yang Tidak Disentuh
- `app/` (Dashboard lama tetap utuh)
- `src/models/`, `src/evaluate.py`, `src/classifier.py`, `src/features.py` (logika lama tetap utuh)
- `data/cache/*.csv` lama (tidak dihapus)

## Kriteria Selesai
- [x] Enam seri bulanan tersimpan (2000-01 s.d. 2026-10).
- [x] `data_freshness` mencatat observasi terakhir.
- [x] `forecast_log` berisi forecast Naive 1–6 bulan, append-only.
- [x] Pipeline idempoten (run kedua menambah 0 baris).
- [x] Tes lolos (16 passed, termasuk tes monthly baru).
- [x] `git diff` tidak menyentuh area terlarang.
- [x] Tidak ada secret di log.
- [x] Workflow mingguan punya `permissions: contents: write` dan `concurrency`; workflow harian hanya `workflow_dispatch`.

B1 selesai. Siap melangkah ke **B2** (Model, Evaluasi, Backtest, Regime Volatilitas).