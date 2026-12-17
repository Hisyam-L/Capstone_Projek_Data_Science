# Laporan EDA dan Rekomendasi Bisnis: Kost Krisna Aji

> **Batasan penting.** Riwayat sewa dan pembayaran bersifat sintetis. Pola musim, bobot kanal promosi, dan pola keterlambatan bayar adalah **asumsi yang dimasukkan ke generator**, sehingga "temuan" tentang hal itu bukan bukti kondisi nyata. Laporan ini menunjukkan cara analisis bekerja. Kesimpulan untuk pemilik kos perlu dihitung ulang dengan data asli.

Periode: 1 Desember 2022 s.d. 2 Desember 2026. Grafik eksplorasi ada di `notebook_data_science_kost_krisna_aji.ipynb`; definisi metrik di `01_pertanyaan_bisnis_dan_metrik.md`.

## 1. Seberapa penuh kamar kos?

| Periode | Okupansi | Pendapatan diterima | Dibayar tepat waktu | Median kosong |
|---|---:|---:|---:|---:|
| 2023 | 97,1% | Rp171,3 juta | 80,9% | 6 hari |
| 2024 | 96,9% | Rp172,5 juta | 85,2% | 8 hari |
| 2025 | 96,6% | Rp171,0 juta | 85,3% | 9 hari |
| 2026 (s.d. 2 Des) | 95,8% | Rp151,8 juta | 84,9% | 9 hari |
| **Seluruh periode** (termasuk Des 2022) | **96,7%** | **Rp677,1 juta** | **83,8%** | **8 hari** |

Okupansi stabil di kisaran 96-97%. Per 2 Desember 2026, 9 kamar terisi dan 1 tersedia.

## 2. Berapa pendapatan yang masuk?

Pendapatan tahun penuh berada di kisaran Rp171-172,5 juta. Angka 2026 belum setahun penuh, jadi tidak boleh dibaca sebagai penurunan langsung. Karena paket 3 bulan dibayar di muka, pendapatan per bulan lebih bergejolak daripada okupansi.

## 3. Tunggakan dan kedisiplinan bayar

- Tunggakan per 2 Desember 2026: **Rp0** pada data contoh.
- 83,8% tagihan dibayar tepat waktu; sekitar 1 dari 6 terlambat.
- Keterlambatan lebih sering pada paket 3 bulan (sekitar 21% tagihan yang sudah dibayar) dibanding paket bulanan (sekitar 16%). Jumlah tagihan paket 3 bulan lebih kecil, dan generator tidak membedakan pola bayar per paket, jadi selisih ini kemungkinan besar kebetulan.

## 4. Kamar kosong dan kanal promosi

- 57 pergantian penyewa: median kosong 8 hari, rata-rata 8,4 hari, rentang 2-18 hari.
- Hanya **25 dari 57 (43,9%)** terisi dalam target ≤ 7 hari.
- Dua kejadian dengan tanggal asli: kamar 3 kosong 4 hari, kamar 6 kosong 10 hari.
- Kamar yang terisi Agustus paling cepat (rata-rata 5 hari, n=7). Ini mengikuti asumsi musim di generator dan sampel per bulan kecil (2-8 kejadian).

| Kanal (penyewa baru dalam periode) | Jumlah | Porsi |
|---|---:|---:|
| Teman | 23 | 40,4% |
| Media sosial | 17 | 29,8% |
| Google Maps | 13 | 22,8% |
| Lewat depan kos | 4 | 7,0% |

## 5. Rekomendasi operasional

| Prioritas | Rekomendasi | Dasar | Cara mengukur hasil |
|---|---|---|---|
| 1 | Tanyakan rencana perpanjangan **H-30** dan langsung buka kamar di website bila penyewa akan keluar | Target isi ≤ 7 hari; keluhan awal UMKM adalah kamar kosong 1-2 minggu | % kamar terisi ≤ 7 hari |
| 2 | Kirim pengingat tagihan **H-7 dan H-3** dari dashboard admin | Penagihan masih manual di buku | % dibayar tepat waktu |
| 3 | Jadikan **asal info promosi** kolom wajib di form booking | Data kanal yang nyata belum ada | Penyewa baru per kanal dari data asli |
| 4 | Buat program **referral** kecil untuk penyewa aktif, sebagai uji coba | Kanal teman terbesar di data contoh (perlu dikonfirmasi ke pemilik) | Booking dari referral dalam 3 bulan |
| 5 | Lengkapi profil **Google Maps** dan tautkan ke website | Biaya rendah, menyasar pendatang yang belum punya kenalan | Booking dengan kanal Google Maps |
| 6 | Evaluasi ulang laporan ini setelah 6-12 bulan data asli terkumpul | Riwayat saat ini sintetis | Jalankan ulang dashboard dengan CSV asli |
