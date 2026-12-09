# B4 Visual Spec — Komoditas Dashboard

## 1. Tujuan
Mengubah tampilan menjadi **Stratum**, tagline *"Layers of data. Depth of insight."* Visual only: fungsi dan angka tidak berubah. Bukti keberhasilan: semua angka dan perilaku identik sebelum dan sesudah.

## 2. Warna & Tema Stratum
| Elemen | Nilai |
|---|---|
| Latar shell | `#E9EAEC` |
| Kartu | putih `#FFFFFF`, radius 20px |
| Aksen utama | lime `#B4F04B` |
| Garis tipis / elemen kecil | `#84CC16` (lime terlalu terang untuk garis tipis) |
| Hijau tua | `#0F5B2E` |
| Teks / hitam | `#111111` |
| Emas | **hanya di logo** |
| Navigasi | pill horizontal di atas lewat `st.page_link`, sidebar bawaan disembunyikan |

## 3. Palet Grafik Plotly (dibangun ulang dari token, tanpa emas)
- Warnir utama: hitam, hijau tua (`#0F5B2E`), lime (`#B4F04B`), abu netral untuk seri pembanding
- Seri yang harus dibedakan banyak (6 komoditas) memakai kombinasi warna **dan** gaya garis/penanda agar tetap terbaca
- Pita interval memakai warna seri dengan transparansi; label coverage tetap tampil
- Badge regime: Tinggi dan Rendah dibedakan teks dan warna
- Merah/hijau untuk naik/turun punya penanda tambahan (tanda +/−, panah)

## 4. Element yang Sudah Ada dan Harus Ditenuhi
- **`app/_theme.py`**: Diperbarui token dan CSS sesuai Stratum
- **`.streamlit/config.toml`**: Dikesuaikan tema dasar
- **CSS/aset visual di `app/`**: Penataan layout dan komponen tampilan
- **Penataan layout dan komponen tampilan di halaman**: 5 halaman dikonsisten dengan tema
- **`docs/`**: Dokumentasi spesifikasi dan completion

## 5. Element yang TIDAK BOLEH Diseleweng
- `src/`, `pipeline/`, `.github/`, `data/`, `notebooks/`, dan **logika** di halaman
- Fungsi dan angka identik sebelum/disudah (bukti: selisih nol)
- Fitur baru, perubahan model, pipeline, data, isi analisis

## 6. Aturan Turunan
- Tidak menambah fitur, halaman, atau mengubah isi teks klaim/label dari B3
- Tidak ada secret di log, file, atau commit

## 7. Verifikasi
- Tes snapshot angka sebelum/sesudah (tidak bergantung jaringan)
- `python -m pytest tests` tetap lolos
- Smoke test halaman dari B3 lolos
- Cek manual per halaman pada lebar desktop dan sempit
- Mode data kosong (track record live kosong)
- Data basi
- Cek kontras teks utama terhadap kartu putih dan shell abu

## 8. Kriteria Selesai
- [ ] 5 halaman memakai token Stratum; emas hanya di logo
- [ ] Nav pill horizontal lewat `st.page_link` berfungsi di semua halaman
- [ ] Snapshot angka dan perilaku identik sebelum/sesudah (selisih nol)
- [ ] Tes lolos; tampilan baik di desktop, layar sempit, dan keadaan kosong
- [ ] `git diff` tidak menyentuh `src/`, `pipeline/`, `.github/`, `data/`, `notebooks/`
- [ ] Tidak ada secret di log, file, atau commit

## 8. Output yang Diharapkan
1. `docs/b4-visual-spec.md` (file ini)
2. `docs/b4-selesai.md`
3. Di setiap gerbang: file yang diubah, perintah, **bukti nyata** (snapshot, tangkapan layar)
4. Daftar hal yang tidak cocok dengan brief besertaalasannya