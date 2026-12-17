# Model Prediksi Risiko Keterlambatan Pembayaran

Dibuat otomatis oleh `scripts/latih_model.py` pada 17-12-2026. Jangan diedit manual; jalankan ulang skrip.

## Tujuan dan label

Memperkirakan apakah suatu tagihan sewa akan dibayar **terlambat** (setelah jatuh tempo), supaya pengelola bisa
mengingatkan penyewa lebih dulu. Satu baris data = satu tagihan.

- Label `telat` = 1 jika `tanggal_bayar > jatuh_tempo`, atau belum dibayar padahal jatuh tempo sudah lewat per 2026-12-02.
- Tagihan yang jatuh temponya belum tiba dan belum dibayar tidak diberi label (dipakai untuk prediksi, bukan latihan).

## Data dan pembagian

| Keterangan | Nilai |
|---|---|
| Tagihan berlabel | 374 (terlambat: 62 = 16.6%) |
| Data latih | 297 tagihan (16.2% terlambat) |
| Data uji | 77 tagihan (18.2% terlambat) |
| Cara membagi | 80/20, stratified menurut label, dan satu penyewa (`id_sewa`) tidak terpecah ke dua sisi (`StratifiedGroupKFold`, seed 42) |

## Fitur (semua diketahui saat jatuh tempo)

`paket_bulan`, `tagihan_ke`, `lama_tinggal_hari`, `lama_kosong_sebelum_masuk`, `is_penyewa_pertama`, `is_tagihan_pertama`,
`bulan_sin`, `bulan_cos`, `awal_semester`, `kanal_promosi`, `tipe_kamar`, serta riwayat tagihan sebelumnya pada sewa yang sama:
`telat_sebelumnya`, `rasio_telat_sebelumnya`, `rata2_selisih_sebelumnya`, `maks_telat_sebelumnya`.
Definisi lengkap ada di `docs/05_kamus_data.md`.

## Pencegahan kebocoran data (data leakage)

1. Riwayat pembayaran hanya memakai pembayaran yang sudah terjadi sampai tanggal jatuh tempo tagihan yang diprediksi.
   Tagihan sebelumnya yang belum dibayar pada saat itu dihitung terlambat sebanyak hari yang sudah lewat.
2. Fitur agregat per penyewa dari `kost_krisna_aji_clean.csv` (mis. `rasio_telat`, `maks_telat_hari`) **tidak dipakai**,
   karena dihitung dari seluruh tagihan penyewa, termasuk tagihan yang sedang diprediksi.
3. Imputasi, scaling, dan encoding berada di dalam `Pipeline`, jadi hanya belajar dari data latih.
4. Penyewa yang sama tidak muncul di data latih dan uji sekaligus.
5. Pemilihan model memakai validasi silang pada data latih saja. Data uji dipakai satu kali untuk pelaporan.

## Perbandingan model

Validasi silang pada data latih (5-fold x 3 ulangan, rata-rata):

| Model | F1 | PRECISION | RECALL | PR-AUC | ROC-AUC |
|---|---|---|---|---|---|
| Baseline (selalu tepat waktu) | 0.000 | 0.000 | 0.000 | 0.161 | 0.500 |
| Logistic Regression | 0.233 | 0.171 | 0.387 | 0.271 | 0.560 |
| Random Forest | 0.160 | 0.193 | 0.145 | 0.248 | 0.489 |

Data uji (model dilatih pada data latih, ambang keputusan 0.5):

| Model | F1 | PRECISION | RECALL | PR-AUC | ROC-AUC |
|---|---|---|---|---|---|
| Baseline (selalu tepat waktu) | 0.000 | 0.000 | 0.000 | 0.182 | 0.500 |
| Logistic Regression | 0.230 | 0.149 | 0.500 | 0.156 | 0.380 |
| Random Forest | 0.069 | 0.067 | 0.071 | 0.162 | 0.363 |

Metrik yang sama dipakai untuk semua model. Akurasi tidak dipakai karena model "selalu tepat waktu" saja sudah
mencapai akurasi 82% pada data uji tetapi tidak menemukan satu pun tagihan terlambat (recall 0).

**Model terpilih: Logistic Regression**, karena PR-AUC validasi silang tertinggi di antara model non-baseline
(0.271). PR-AUC dipilih sebagai kriteria karena kelas terlambat jarang dan nilainya tidak
bergantung pada ambang keputusan.

## Fitur paling berpengaruh (Logistic Regression, permutation importance pada data uji, penurunan PR-AUC)

| Fitur | Penurunan |
|---|---|
| kanal_promosi | 0.006 |
| telat_sebelumnya | 0.003 |
| is_tagihan_pertama | 0.003 |
| bulan_sin | 0.002 |
| rata2_selisih_sebelumnya | 0.001 |

Penurunan yang sangat kecil seperti ini tidak boleh ditafsirkan sebagai pola bisnis, karena modelnya sendiri belum terbukti bisa memprediksi.

## Kesimpulan dan keterbatasan

Hasilnya tidak konsisten. Pada validasi silang PR-AUC (0.271) sedikit di atas proporsi tagihan terlambat (0.162), tetapi pada data uji (0.156) tidak lebih baik daripada menebak acak (0.182). Kemampuan memprediksi **belum terbukti**. Gunakan sebagai pengingat tambahan saja, bukan sebagai dasar keputusan.

- Riwayat sewa dan pembayaran bersifat **sintetis**. Generator (`buat_data_sintetis.py`) menentukan keterlambatan
  secara acak per tagihan dan tidak memodelkan kebiasaan bayar tiap penyewa, sehingga pola yang bisa dipelajari terbatas.
- Data uji hanya 77 tagihan (14 terlambat), jadi metrik mudah berubah bila pembagian data berubah.
- Model perlu dilatih ulang (`python scripts/latih_model.py --input folder_data_asli`) setelah pengelola mengisi data asli.
- Ambang 0.5 dengan `class_weight` seimbang membuat model lebih banyak menandai "risiko tinggi" (recall naik, precision turun).
