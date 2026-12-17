# Sumber dan Kualitas Data

## Sumber

| File | Baris | Sumber |
|---|---|---|
| `kamar.csv` | 10 | Jumlah kamar dan tarif: **asli** (pengelola) |
| `sewa.csv` | 67 | **Sintetis**, dari `buat_data_sintetis.py` (seed 42). Dua kejadian memakai tanggal asli: kamar 3 (kosong 20-11-2026, terisi 24-11-2026) dan kamar 6 (kosong 01-11-2026, terisi 11-11-2026) |
| `pembayaran.csv` | 383 | **Sintetis**, dari generator yang sama |

Asumsi generator (peluang keluar, lama kosong, pengali musim, bobot kanal promosi, pola bayar) tertulis di bagian `ASUMSI` pada `buat_data_sintetis.py`.

## Temuan dan penanganan

| Temuan | Penanganan |
|---|---|
| Kolom tanggal terbaca sebagai teks | Dikonversi ke datetime |
| 9 `tanggal_keluar` kosong | Penyewa masih aktif. Ditandai `is_aktif`, durasi dihitung sampai cutoff 02-12-2026 |
| 9 `tanggal_bayar` kosong | Tagihan berikutnya yang belum jatuh tempo. Tidak diimputasi |
| Lama kosong tidak ada untuk penyewa pertama tiap kamar | Ditandai `is_penyewa_pertama`, diisi median (8 hari) untuk dataset model. KPI dashboard tidak memakai nilai imputasi |
| Distribusi miring (durasi, nominal, selisih bayar) | Yeo-Johnson + RobustScaler pada dataset model. Outlier tidak dihapus |
| Kolom konstan (`tipe`, `sumber`) | Tidak dipakai sebagai fitur |
| Duplikat, relasi antar tabel, tumpang tindih penyewa | Dicek, tidak ditemukan masalah |

## Privasi

Dataset tidak memuat nama, nomor telepon, atau NIK. Penyewa hanya diwakili ID sintetis (`P001` dst.). Ekspor untuk tim AE tidak memuat data penyewa maupun transaksi.
