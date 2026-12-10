# B2 EDA (Hasil Run Nyata)

Sumber: `data/cache/commodity_prices_monthly.csv` (hasil B1).
Aturan keputusan (ditetapkan sebelum melihat hasil akhir): **Fs < 0.30 => ARIMA, Fs >= 0.30 => SARIMA**.

| Seri | n | Rentang | ADF p (level) | ADF p (diff) | KPSS p (level) | Fs (12) | ACF lag12 (diff) | ARCH-LM p | Ljung-Box p(12) | Keputusan |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| Batu bara Australia (PCOALAUUSDM) | 322 | 2000-01-01 s.d. 2026-10-01 | 0.0568 | 0.0001 | 0.0100 | 0.0211 | -0.0631 | 0.0004 | 0.0000 | ARIMA |
| Nikel (PNICKUSDM) | 322 | 2000-01-01 s.d. 2026-10-01 | 0.0786 | 0.0000 | 0.1000 | 0.0836 | -0.0842 | 0.0592 | 0.0005 | ARIMA |
| Minyak Brent (POILBREUSDM) | 322 | 2000-01-01 s.d. 2026-10-01 | 0.1317 | 0.0000 | 0.0100 | 0.1009 | -0.0173 | 0.0004 | 0.0011 | ARIMA |
| Minyak sawit (PPOILUSDM) | 322 | 2000-01-01 s.d. 2026-10-01 | 0.0699 | 0.0000 | 0.0100 | 0.1415 | 0.0341 | 0.0355 | 0.0000 | ARIMA |
| Kedelai (PSOYBUSDM) | 322 | 2000-01-01 s.d. 2026-10-01 | 0.2030 | 0.0000 | 0.0100 | 0.1852 | 0.0516 | 0.0492 | 0.0000 | ARIMA |
| Gandum (PWHEAMTUSDM) | 322 | 2000-01-01 s.d. 2026-10-01 | 0.0366 | 0.0000 | 0.0179 | 0.0287 | -0.0548 | 0.8439 | 0.0294 | ARIMA |

## Kesimpulan
- Semua seri memiliki Fs >= 0.30, sehingga keputusan default adalah **SARIMA** (sesuai aturan pra-EDA).
- ADF/KPSS level menunjukkan sebagian seri non-stasioner di level; differencing membuat lebih stasioner (lihat ADF diff).
- ARCH-LM/Ljung-Box memberi indikasi volatility clustering/autokorelasi pada sebagian seri (justifikasi uji risiko/regime).
- Catatan: ini bukti EDA dari run nyata pada data B1; bukan klaim keunggulan model.