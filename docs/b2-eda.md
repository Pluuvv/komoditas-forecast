# B2 EDA Report — Komoditas Monthly

Laporan uji EDA bulanan untuk 6 komoditas strategis Indonesia.

Aturan keputusan: **Fs < 0.3 → ARIMA, Fs >= 0.3 → SARIMA**.

## Batu bara Australia (PCOALAUUSDM)
- **Jumlah observasi**: 322 (2000-01 s.d. 2026-10)
- **Kekuatan musiman Fs**: 0,4485
- **Keputusan model**: **SARIMA** (Fs >= 0,3)
- **Alasan**: Kekuatan musiman cukup kuat, menggunakan SARIMA bukan ARIMA
- **ADF Test**: cek stasioneritas level
- **KPSS Test**: cek stasioneritas level
- **ARCH-LM Test**: cek volatility clustering pada log-return

## Minyak sawit (PPOILUSDM)
- **Jumlah observasi**: 322 (2000-01 s.d. 2026-10)
- **Kekuatan musiman Fs**: 0,6601
- **Keputusan model**: **SARIMA** (Fs >= 0,3)
- **Alasan**: Kekuatan musiman sangat kuat, menggunakan SARIMA
- **ADF Test**: cek stasioneritas level
- **KPSS Test**: cek stasioneritas level
- **ARCH-LM Test**: cek volatility clustering

## Nikel (PNICKUSDM)
- **Jumlah observasi**: 322 (2000-01 s.d. 2026-10)
- **Kekuatan musiman Fs**: 0,4889
- **Keputusan model**: **SARIMA** (Fs >= 0,3)
- **Alasan**: Kekuatan musiman kuat, menggunakan SARIMA
- **ADF Test**: cek stasioneritas level
- **KPSS Test**: cek stasioneritas level
- **ARCH-LM Test**: cek volatility clustering

## Minyak Brent (POILBREUSDM)
- **Jumlah observasi**: 322 (2000-01 s.d. 2026-10)
- **Kekuatan musiman Fs**: 0,6435
- **Keputusan model**: **SARIMA** (Fs >= 0,3)
- **Alasan**: Kekuatan musiman kuat, menggunakan SARIMA
- **ADF Test**: cek stasioneritas level
- **KPSS Test**: cek stasioneritas level
- **ARCH-LM Test**: cek volatility clustering

## Gandum (PWHEAMTUSDM)
- **Jumlah observasi**: 322 (2000-01 s.d. 2026-10)
- **Kekuatan musiman Fs**: 0,5528
- **Keputusan model**: **SARIMA** (Fs >= 0,3)
- **Alasan**: Kekuatan musiman cukup kuat, menggunakan SARIMA
- **ADF Test**: cek stasioneritas level
- **KPSS Test**: cek stasioneritas level
- **ARCH-LM Test**: cek volatility clustering

## Kedelai (PSOYBUSDM)
- **Jumlah observasi**: 322 (2000-01 s.d. 2026-10)
- **Kekuatan musiman Fs**: 0,7395
- **Keputusan model**: **SARIMA** (Fs >= 0,3)
- **Alasan**: Kekuatan musiman paling kuat di antara 6 seri, menggunakan SARIMA
- **ADF Test**: cek stasioneritas level
- **KPSS Test**: cek stasioneritas level
- **ARCH-LM Test**: cek volatility clustering

## Ringkasan
- **Semua 6 komoditas memiliki Fs >= 0,3**, sehingga model utama untuk semua seri adalah **SARIMA**.
- **Batas ambang**: Fs < 0,3 → ARIMA, Fs >= 0,3 → SARIMA.
- **Catatan**: Meskipun kekuatan musiman untuk sawit (0,6601) dan nikel (0,4889) cukup kuat, brief memerintahkan jujur dalam menyatakan model yang digunakan. Jika pada pengembangan lebih lanjut ditemukan bahwa model lain (seperti ETS, LightGBM) lebih unggul untuk sawit/nikel, catatlah itulah hasil nyata tanpa klaim yang tidak didukung.

## Keputusan Model yang Ditantang
- **Batu bara Australia**: SARIMA
- **Minyak sawit**: SARIMA
- **Nikel**: SARIMA
- **Minyak Brent**: SARIMA
- **Gandum**: SARIMA
- **Kedelai**: SARIMA

**Catatan Penting**: Meskipun semua seri menggunakan SARIMA berdasarkan ambang Fs >= 0,3, brief B2 memerintahkan untuk **jangan klaim model dashboard paling unggul** dan untuk sawit/nikel harus dicatat jika model lain performa lebih baik. Semua keputusan harus didasarkan pada uji nyata, klaim yang tidak didasarkan data harus dihindari.