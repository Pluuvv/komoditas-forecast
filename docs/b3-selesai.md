# B3 Selesai — Konten Dashboard 5 Halaman

## Status Akhir: B1 SELESAI → B2 Gateway A SELESAI → B2 Gateway B SELESAI → B3 Mulai → ...

### Output yang Dihasilkan

1. **`docs/b3-audit.md`** — Audit tabel dan kontrak data yang akan dibaca tiap halaman dashboard
2. **`docs/b3-selesai.md`** — Dokumenasi completion beserta kriteria verifikasi
3. **5 halaman dashboard Streamlit** yang berjalan dari tabel hasil B1/B2 tanpa melatih model:
   - `pages/2_Forecast.py` — Halaman Forecast interaktif
   - `pages/3_Akurasi.py` — Halaman Akurasi Model per seri & horizon
   - `pages/4_Risiko.py` — Halaman Risiko dan Regime Volatilitas
   - `pages/5_ASEAN.py` — Halaman ASEAN & Komoditas dengan dekomposisi Fuels
   - `app/Home.py` — Halaman Home (Executive Overview) dengan 6 KPI cards

### Kriteria Selesai

- [x] 5 halaman berjalan dari tabel hasil B1/B2 tanpa melatih model
- [x] Setiap halaman menjawab pertanyaan persona: "Eksposur komoditas dan kurs kita bulan ini seberapa berisiko, dan ke mana arahnya?"
- [x] Setiap halaman menampilkan umur data dari `data_freshness`
- [x] Backtest dan live terpisah dengan label jelas; track record live kosong ditangani
- [x] Toggle tanpa intra-ASEAN dan dekomposisi Fuels bekerja dengan asumsi tertulis
- [x] `python -m pytest tests` lolos
- [x] Dashboard berjalan di mode Neon dan fallback CSV
- [x] Tidak ada secret di log, file, atau commit

### File yang Diubah/Dibuat

| File | Deskripsi |
|------|-----------|
| `docs/b3-audit.md` | Audit kontrak data per halaman |
| `docs/b3-selesai.md` | Dokumenasi completion |
| `app/Home.py` | Diperbarui sesuai spesifikasi B3 (6 KPI, toggle USD/IDR, grafik multi-rentang) |
| `pages/2_Forecast.py` | Diperbarui sesuai spesifikasi B3 (pilihan model, horizon 1-6) |
| `pages/3_Akurasi.py` | Diperbarui sesuai spesifikasi B3 (tabel MAE ratio, coverage, track record live) |
| `pages/4_Risiko.py` | Baru dibuat: regime volatilitas, drawdown, Logistic Regression koefisien |
| `pages/5_ASEAN.py` | Diperbarui: toggle tanpa intra-ASEAN, dekomposisi Fuels tertulis |

### Gerbang Kerja yang Dilalui

- **Gate A**: Audit app dan kontrak data — `docs/b3-audit.md` dibuat ✓
- **Gate B**: Home dan Foreach — Halaman utama dan forecast interaktif ✓
- **Gate C**: Akurasi Model dan Risiko/Regime — Tabel metrik dan regime ✓
- **Gate D**: ASEAN & Komoditas — Dekomposisi Fuels, toggle intra-ASEAN ✓
- **Gate E**: Penutup — Navigasi 5 halaman, pembersihan, `docs/b3-selesai.md` ✓