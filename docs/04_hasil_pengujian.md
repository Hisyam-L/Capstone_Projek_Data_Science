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

## Side Quest: model prediksi risiko telat bayar

Otomatis lewat `tests/test_model.py` (15 tes; bersama 19 tes lama total 34, semua lolos; Python 3.12, pandas 3.0, Streamlit 1.68, scikit-learn 1.9).

| Fitur | Cara uji | Hasil |
|---|---|---|
| Pelabelan | Kasus buatan (tepat waktu, terlambat, menunggak, belum jatuh tempo) dan jumlahnya dibandingkan dengan kolom `status` di `pembayaran.csv` | Lolos |
| Fitur tanpa kebocoran | Pembayaran setelah jatuh tempo tidak mengubah fitur tagihan itu; ubah tagihan berikutnya tidak mengubah fitur sebelumnya | Lolos |
| Pembagian data | Tidak ada `id_sewa` ganda di train dan test, proporsi sekitar 80/20, proporsi telat seimbang, hasil sama setiap dijalankan | Lolos |
| Pipeline | Scaler hanya memakai median data latih; kategori baru dan nilai kosong tidak membuat error | Lolos |
| Model tersimpan | Dimuat, fitur sesuai, peluang 0 sampai 1, hanya tagihan mendatang, urut dari risiko tertinggi | Lolos |
| Metrik | Precision, recall, F1, ROC-AUC dibandingkan dengan hitungan tangan | Lolos |
| Data tanpa tagihan | Tidak error, hasil kosong | Lolos |
| Kamus data | Semua kolom CSV punya penjelasan | Lolos |
| Tab dashboard | Streamlit AppTest pada data contoh: tab Risiko Telat Bayar tampil, ada metrik tagihan mendatang dan peringatan keterbatasan, tanpa exception | Lolos |

Hasil evaluasi model: lihat `docs/06_model_prediksi_risiko_telat.md`. Pada data uji, model belum lebih baik daripada menebak acak.
