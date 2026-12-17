# Kamus Data

Dibuat otomatis oleh `scripts/buat_kamus_data.py`; jangan diedit manual. Riwayat sewa dan pembayaran bersifat **sintetis**, kecuali kolom yang ditandai asli dari pengelola. Kolom `contoh` diambil dari baris pertama yang terisi.

## `kamar.csv`

Satu baris per kamar. (10 baris, 5 kolom)

| Kolom | Tipe | Arti | Contoh | Kosong |
|---|---|---|---|---|
| `nomor_kamar` | integer | Nomor kamar (1 sampai 10). | 1 | 0 |
| `tipe` | string | Tipe kamar. Saat ini semua `standar`. | standar | 0 |
| `tarif_bulanan` | integer | Tarif sewa per bulan (Rp). Data asli dari pengelola. | 1500000 | 0 |
| `tarif_per_3_bulan` | integer | Tarif paket 3 bulan (Rp). Data asli dari pengelola. | 4200000 | 0 |
| `sumber` | string | Asal data baris ini. | asli (pengelola) | 0 |

## `sewa.csv`

Satu baris per kontrak sewa (satu penyewa menempati satu kamar). (67 baris, 10 kolom)

| Kolom | Tipe | Arti | Contoh | Kosong |
|---|---|---|---|---|
| `id_sewa` | string | ID kontrak sewa (kunci utama). | S001 | 0 |
| `id_penyewa` | string | ID penyewa samaran. Tidak memuat nama atau kontak. | P001 | 0 |
| `nomor_kamar` | integer | Kamar yang disewa (mengacu ke `kamar.csv`). | 1 | 0 |
| `tanggal_masuk` | date (YYYY-MM-DD) | Tanggal penyewa mulai menempati kamar. | 2022-10-22 | 0 |
| `tanggal_keluar` | date (YYYY-MM-DD) | Tanggal penyewa keluar. Kosong berarti masih menghuni pada tanggal cutoff. | 2023-04-22 | 9 |
| `paket_bulan` | integer | Panjang satu periode sewa/tagihan dalam bulan (1 atau 3). | 3 | 0 |
| `kanal_promosi` | string | Dari mana penyewa tahu kos ini (teman, media sosial, google maps, lewat depan kos). | lewat depan kos | 0 |
| `sumber` | string | Asal data baris ini (sintetis atau asli). | sintetis | 0 |
| `masuk_dari_data_asli` | boolean | True jika tanggal masuk berasal dari kejadian nyata yang dilaporkan pengelola. | False | 0 |
| `keluar_dari_data_asli` | boolean | True jika tanggal keluar berasal dari kejadian nyata yang dilaporkan pengelola. | False | 0 |

## `pembayaran.csv`

Satu baris per tagihan sewa. (383 baris, 7 kolom)

| Kolom | Tipe | Arti | Contoh | Kosong |
|---|---|---|---|---|
| `id_tagihan` | string | ID tagihan (kunci utama). | T0001 | 0 |
| `id_sewa` | string | Kontrak sewa pemilik tagihan (mengacu ke `sewa.csv`). | S001 | 0 |
| `jatuh_tempo` | date (YYYY-MM-DD) | Tanggal jatuh tempo tagihan. | 2022-10-22 | 0 |
| `tanggal_bayar` | date (YYYY-MM-DD) | Tanggal tagihan dibayar. Kosong berarti belum dibayar. | 2022-10-21 | 9 |
| `nominal` | integer | Jumlah tagihan (Rp). | 4200000 | 0 |
| `status` | string | `lunas tepat waktu`, `lunas terlambat`, `menunggak`, atau `belum jatuh tempo` (per tanggal cutoff). | lunas tepat waktu | 0 |
| `sumber` | string | Asal data baris ini. | sintetis | 0 |

## `kost_krisna_aji_clean.csv`

Satu baris per kontrak sewa, skala asli, hasil cleaning dan feature engineering (`scripts/clean_data.py`). Cocok untuk model berbasis pohon. (67 baris, 25 kolom)

| Kolom | Tipe | Arti | Contoh | Kosong |
|---|---|---|---|---|
| `id_sewa` | string | ID kontrak sewa. | S001 | 0 |
| `nomor_kamar` | integer | Kamar yang disewa. | 1 | 0 |
| `paket_bulan` | integer | Panjang periode sewa dalam bulan (1 atau 3). | 3 | 0 |
| `kanal_promosi` | string | Kanal promosi penyewa. | lewat depan kos | 0 |
| `masuk_dari_data_asli` | integer | 1 jika tanggal masuk berasal dari data asli pengelola, selain itu 0. | 0 | 0 |
| `keluar_dari_data_asli` | integer | 1 jika tanggal keluar berasal dari data asli pengelola, selain itu 0. | 0 | 0 |
| `durasi_sewa_hari` | integer | Lama tinggal dalam hari. Untuk penyewa aktif dihitung sampai tanggal cutoff. | 182 | 0 |
| `is_aktif` | integer | 1 jika masih menghuni pada tanggal cutoff (tanggal keluar kosong). | 0 | 0 |
| `is_penyewa_pertama` | integer | 1 jika penghuni pertama kamar tersebut (tidak ada penyewa sebelumnya). | 1 | 0 |
| `lama_kosong_imputed` | float | Hari kamar kosong sebelum penyewa ini masuk. Penghuni pertama diisi median. | 8 | 0 |
| `kuartal_masuk` | integer | Kuartal tanggal masuk (1 sampai 4). | 4 | 0 |
| `bulan_sin` | float | Sinus bulan masuk, sin(2 pi bulan / 12). Menjaga Desember dekat dengan Januari. | -0.866 | 0 |
| `bulan_cos` | float | Kosinus bulan masuk, cos(2 pi bulan / 12). | 0.5 | 0 |
| `tarif_bulanan` | integer | Tarif sewa per bulan kamar tersebut (Rp). | 1500000 | 0 |
| `tarif_per_3_bulan` | integer | Tarif paket 3 bulan kamar tersebut (Rp). | 4200000 | 0 |
| `total_tagihan` | integer | Jumlah tagihan yang terbentuk untuk kontrak ini. | 2 | 0 |
| `total_tagihan_lunas` | integer | Jumlah tagihan yang sudah dibayar. | 2 | 0 |
| `total_nominal_bayar` | integer | Total uang yang sudah dibayar penyewa (Rp). | 8400000 | 0 |
| `rata2_selisih_bayar` | float | Rata-rata (tanggal bayar - jatuh tempo) dalam hari. Negatif = bayar lebih awal. | -1 | 0 |
| `maks_telat_hari` | float | Selisih hari terbesar (tanggal bayar - jatuh tempo) pada kontrak ini. | -1 | 0 |
| `rasio_telat` | float | Proporsi tagihan yang `lunas terlambat` (0 sampai 1). | 0 | 0 |
| `durasi_sewa_hari_yj` | float | `durasi_sewa_hari` setelah transformasi Yeo-Johnson (mengurangi kemiringan). | 10.938 | 0 |
| `total_nominal_bayar_yj` | float | `total_nominal_bayar` setelah transformasi Yeo-Johnson. | 27.322 | 0 |
| `rata2_selisih_bayar_yj` | float | `rata2_selisih_bayar` setelah transformasi Yeo-Johnson. | -1.252 | 0 |
| `maks_telat_hari_yj` | float | `maks_telat_hari` setelah transformasi Yeo-Johnson. | -1.297 | 0 |

## `kost_krisna_aji_preprocessed_ready.csv`

Satu baris per kontrak sewa, sudah di-scaling dan di-encode (RobustScaler + one-hot). Cocok untuk model linear/berbasis jarak. Perhatian: scaler dilatih pada seluruh data, jadi jangan dipakai langsung untuk evaluasi model (lihat `data_model/` untuk data yang sudah dibagi). (67 baris, 20 kolom)

| Kolom | Tipe | Arti | Contoh | Kosong |
|---|---|---|---|---|
| `id_sewa` | string | ID kontrak sewa. | S001 | 0 |
| `paket_bulan` | float | `paket_bulan` setelah RobustScaler. | 1 | 0 |
| `kuartal_masuk` | float | `kuartal_masuk` setelah RobustScaler. | 0.5 | 0 |
| `lama_kosong_imputed` | float | `lama_kosong_imputed` setelah RobustScaler. | 0 | 0 |
| `bulan_sin` | float | `bulan_sin` setelah RobustScaler. | -0.268 | 0 |
| `bulan_cos` | float | `bulan_cos` setelah RobustScaler. | 0.5 | 0 |
| `total_tagihan` | float | `total_tagihan` setelah RobustScaler. | -0.4 | 0 |
| `total_tagihan_lunas` | float | `total_tagihan_lunas` setelah RobustScaler. | -0.4 | 0 |
| `rasio_telat` | float | `rasio_telat` setelah RobustScaler. | 0 | 0 |
| `durasi_sewa_hari_yj` | float | `durasi_sewa_hari_yj` setelah RobustScaler. | 0.005 | 0 |
| `total_nominal_bayar_yj` | float | `total_nominal_bayar_yj` setelah RobustScaler. | 0.107 | 0 |
| `rata2_selisih_bayar_yj` | float | `rata2_selisih_bayar_yj` setelah RobustScaler. | -0.253 | 0 |
| `maks_telat_hari_yj` | float | `maks_telat_hari_yj` setelah RobustScaler. | -0.466 | 0 |
| `kanal_promosi_lewat depan kos` | float | One-hot: 1 jika kanal promosi = lewat depan kos. Kategori acuan: google maps. | 1 | 0 |
| `kanal_promosi_media sosial` | float | One-hot: 1 jika kanal promosi = media sosial. | 0 | 0 |
| `kanal_promosi_teman` | float | One-hot: 1 jika kanal promosi = teman. | 0 | 0 |
| `is_aktif` | float | 1 jika masih menghuni pada tanggal cutoff. | 0 | 0 |
| `is_penyewa_pertama` | float | 1 jika penghuni pertama kamar tersebut. | 1 | 0 |
| `masuk_dari_data_asli` | float | 1 jika tanggal masuk berasal dari data asli pengelola. | 0 | 0 |
| `keluar_dari_data_asli` | float | 1 jika tanggal keluar berasal dari data asli pengelola. | 0 | 0 |

## `data_model/train.csv`

Satu baris per tagihan berlabel (80% untuk latihan). `data_model/test.csv` berstruktur sama (20% untuk uji). Dibuat oleh `scripts/latih_model.py`. Semua fitur hanya memakai informasi yang sudah diketahui pada tanggal jatuh tempo. (297 baris, 20 kolom)

| Kolom | Tipe | Arti | Contoh | Kosong |
|---|---|---|---|---|
| `id_tagihan` | string | ID tagihan. | T0007 | 0 |
| `id_sewa` | string | Kontrak sewa pemilik tagihan. Dipakai untuk memastikan satu penyewa tidak terpecah ke train dan test. | S003 | 0 |
| `nomor_kamar` | integer | Kamar yang disewa. Tidak dipakai sebagai fitur model. | 1 | 0 |
| `jatuh_tempo` | date (YYYY-MM-DD) | Tanggal jatuh tempo tagihan. Tidak dipakai sebagai fitur model. | 2024-05-01 | 0 |
| `paket_bulan` | integer | Panjang periode sewa dalam bulan (1 atau 3). | 3 | 0 |
| `tagihan_ke` | integer | Urutan tagihan ini dalam kontrak sewanya (1 = tagihan pertama). | 1 | 0 |
| `lama_tinggal_hari` | integer | Hari dari tanggal masuk sampai jatuh tempo tagihan ini. | 0 | 0 |
| `lama_kosong_sebelum_masuk` | float | Hari kamar kosong sebelum penyewa ini masuk. Kosong untuk penghuni pertama (diimputasi median di dalam pipeline). | 4 | 47 |
| `bulan_sin` | float | Sinus bulan jatuh tempo. | 0.5 | 0 |
| `bulan_cos` | float | Kosinus bulan jatuh tempo. | -0.866 | 0 |
| `telat_sebelumnya` | integer | Jumlah tagihan sebelumnya pada kontrak yang sama yang terlambat, sebagaimana diketahui saat jatuh tempo. | 0 | 0 |
| `rasio_telat_sebelumnya` | float | Proporsi tagihan sebelumnya yang terlambat (0 jika belum ada tagihan sebelumnya). | 0 | 0 |
| `rata2_selisih_sebelumnya` | float | Rata-rata selisih hari bayar (bayar - jatuh tempo) tagihan sebelumnya. 0 jika belum ada. | 0 | 0 |
| `maks_telat_sebelumnya` | float | Selisih hari terbesar tagihan sebelumnya. 0 jika belum ada. | 0 | 0 |
| `is_penyewa_pertama` | integer | 1 jika penghuni pertama kamar tersebut. | 0 | 0 |
| `is_tagihan_pertama` | integer | 1 jika ini tagihan pertama pada kontrak. | 1 | 0 |
| `awal_semester` | integer | 1 jika bulan jatuh tempo Januari, Februari, Agustus, atau September (periode masuk kuliah). | 0 | 0 |
| `kanal_promosi` | string | Kanal promosi penyewa. | teman | 0 |
| `tipe_kamar` | string | Tipe kamar. | standar | 0 |
| `telat` | integer | Label/target. 1 = dibayar setelah jatuh tempo atau belum dibayar padahal sudah lewat jatuh tempo, 0 = tepat waktu. | 0 | 0 |
