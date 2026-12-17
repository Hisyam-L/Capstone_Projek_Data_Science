# Hasil Pengujian Data Science

Tanggal uji: 17 Desember 2026. Otomatis: `python -m pytest tests -v` (19 tes, semua lolos; Python 3.13, pandas 3.1, Streamlit 1.68).

| Fitur (project plan bagian F) | Cara uji | Hasil |
|---|---|---|
| Validasi KPI okupansi | Dibandingkan dengan hitungan per hari yang ditulis terpisah, 3 periode | Lolos |
| Validasi KPI pendapatan | Dibandingkan dengan penjumlahan manual per baris, 2 periode | Lolos |
| Klasifikasi status / tunggakan | Kasus buatan: tepat waktu, terlambat, menunggak, belum jatuh tempo | Lolos |
| Filter interaktif | Ubah periode, pilih 1 kamar, kosongkan tipe kamar (Streamlit AppTest) | Lolos |
| Unggah CSV valid | Manual di Chrome: unggah `sewa.csv` + `pembayaran.csv` | Lolos, muncul notifikasi sukses |
| Unggah CSV salah kolom | Manual di Chrome: unggah CSV berkolom `a,b` | Lolos, muncul pesan error tanpa traceback |
| Validasi skema | Kolom hilang, tanggal salah, nominal teks, ID tak terdaftar, penyewa bertumpukan, file tanpa baris | Lolos, semua ditolak |
| Skrip cleaning | Hasil dibandingkan dengan `kost_krisna_aji_clean.csv` dari notebook | Lolos, sama |
| Ekspor data untuk AE | Tanpa nilai kosong, tanpa kolom penyewa, JSON terbaca dan sama | Lolos |
| Sumber data database | Manual: PostgreSQL 16 lokal dengan skema tim FS, user read-only per kolom, data uji kecil | Lolos: KPI tampil, password salah ditolak |
| Database masih kosong | PostgreSQL 16 lokal tanpa penyewa dan tagihan | Lolos: KPI 0, tanpa error |

Belum diuji: database produksi, integrasi dengan web admin FS, pemuatan data oleh pipeline AE, dan dashboard setelah di-deploy (ketiganya butuh tim/akun terkait).
