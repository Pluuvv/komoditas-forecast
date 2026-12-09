# B3 Audit — Komoditas Dashboard

## Tabel yang akan dibaca tiap halaman

- **Home**: prices, fx_usdidr, forecasts, metrics, clf_metrics, asean_df
- **Forecast**: prices, forecasts
- **Akurasi Model**: metrics
- **Risiko dan Regime**: forecasts, metrics, clf_metrics
- **ASEAN & Komoditas**: asean_df, prices

## Kolom yang ada vs yang dibutuhkan

- **prices**: date, commodity, close ✓
- **forecasts**: commodity, model, date, yhat, lower, upper, run_date ✓
- **metrics**: commodity, model, mae, rmse, mape, mase, run_date ✓
- **clf_metrics**: commodity, model, accuracy, precision, recall, f1, roc_auc, train_accuracy, run_date ✓
- **asean_df**: 59.924 baris, 2008-2023, 10 negara, 4 kategori ✓

## Verifikasi satuan

- **ASEAN stats**: total_trade_usd_thousand (ribu USD)
- **Dekomposisi Fuels**: Brent + batu bara, bobot 50:50
- **Sawit, gandum, kedelai**: tidak diklaim terhubung ke data ini

## Output yang diharapkan

- docs/b3-audit.md created
- Daftar perbaikan yang perlu dilakukan
- Verifikasi bahwa dashboard bisa dijalankan tanpa error