# B3 Selesai — Konten Dashboard 5 Halaman

## Status Akhir: B1 → B2 → B3 Selesai

### Output yang Dihasilkan

1. **`docs/b3-audit.md`** — Audit tabel dan kontrak data yang dibaca tiap halaman dashboard.
2. **`docs/b3-selesai.md`** — Dokumentasi penyelesaian beserta kriteria verifikasi.
3. **5 halaman dashboard Streamlit** yang berjalan dari tabel hasil B1/B2 tanpa melatih model:
   - `app/Home.py` — Halaman Home (Executive Overview) dengan 6 KPI cards, toggle USD/IDR, indeks base=100, dan status freshness.
   - `app/pages/1_Forecast.py` — Halaman Forecast interaktif (1–6 bulan, default model berdasar rasio MAE CV).
   - `app/pages/2_Model_Comparison.py` — Halaman Akurasi Model per seri & horizon (rasio MAE vs Naive, coverage, track record live vs backtest terpisah).
   - `app/pages/3_Direction_Classifier.py` — Halaman Risiko & Regime Volatilitas (regime terkini, probabilitas, drawdown, harga IDR, koefisien Logistic Regression).
   - `app/pages/4_ASEANstats.py` — Halaman ASEAN & Komoditas (toggle tanpa intra-ASEAN, dekomposisi harga vs volume khusus Fuels).

### Kriteria Selesai

- [x] 5 halaman berjalan dari tabel hasil B1/B2 tanpa melatih model
- [x] Setiap halaman menjawab pertanyaan persona: *"Eksposur komoditas dan kurs kita bulan ini seberapa berisiko, dan ke mana arahnya?"*
- [x] Setiap halaman menampilkan umur data dari `data_freshness`
- [x] Backtest dan live terpisah dengan label jelas; track record live kosong ditangani
- [x] Toggle tanpa intra-ASEAN dan dekomposisi Fuels bekerja dengan asumsi tertulis
- [x] `python -m pytest tests` lolos
- [x] Dashboard berjalan di mode Neon dan fallback CSV
- [x] Tidak ada secret di log, file, atau commit
