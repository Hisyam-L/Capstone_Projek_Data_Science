# Data Science: Kost Krisna Aji (A26-CS245)

Analisis data operasional dan dashboard bisnis untuk Kost Krisna Aji.

> Riwayat sewa dan pembayaran di repo ini **sintetis**. Hanya jumlah kamar, tarif, dan dua kejadian kosong/terisi yang berasal dari pengelola.

![Dashboard](docs/dashboard.png)

## Isi repo

| Path | Isi |
|---|---|
| `kamar.csv`, `sewa.csv`, `pembayaran.csv` | Dataset sumber |
| `buat_data_sintetis.py` | Generator data sintetis |
| `notebook_data_science_kost_krisna_aji.ipynb` | Assessment, EDA, feature engineering, preprocessing |
| `notebook_model_prediksi_risiko_telat.ipynb` | Pelabelan, feature engineering, split data, pelatihan dan evaluasi model risiko telat bayar |
| `scripts/clean_data.py` | Cleaning yang dapat dijalankan ulang (hasil sama dengan notebook) |
| `scripts/export_ae.py`, `data_ae/` | Ekspor data untuk tim AI Engineer + cara pakai + `kamus_data.csv` |
| `scripts/buat_kamus_data.py` | Membuat kamus data (`docs/05_kamus_data.md`) dan memeriksa semua kolom sudah dijelaskan |
| `scripts/latih_model.py`, `dashboard/risiko.py` | Label, fitur, split, dan pelatihan model risiko telat bayar |
| `data_model/` | `train.csv` (80%) dan `test.csv` (20%) tagihan berlabel |
| `models/` | Model terlatih (`.joblib`) dan metriknya (`metrik_model.json`) |
| `dashboard/` | Dashboard Streamlit |
| `docs/` | Pertanyaan bisnis, kualitas data, laporan EDA + rekomendasi, hasil pengujian |
| `tests/` | Pengujian otomatis |

## Menjalankan

Butuh Python 3.11+.

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
streamlit run dashboard/app.py    # buka http://localhost:8501
```

Perintah lain:

```bash
python scripts/clean_data.py
python scripts/export_ae.py --per 2026-12-02
python scripts/buat_kamus_data.py
python scripts/latih_model.py     # latih ulang model + tulis docs/06_model_prediksi_risiko_telat.md
pip install -r requirements-dev.txt && python -m pytest tests -v
```

## Model prediksi risiko telat bayar

Memperkirakan tagihan mana yang kemungkinan dibayar terlambat (label `telat`), ditampilkan di tab **Risiko Telat Bayar** pada dashboard.
Detail lengkap, tabel perbandingan model, dan keterbatasan ada di [`docs/06_model_prediksi_risiko_telat.md`](docs/06_model_prediksi_risiko_telat.md);
definisi kolom ada di [`docs/05_kamus_data.md`](docs/05_kamus_data.md).

- **Data**: satu baris per tagihan. Data dibagi 80/20 (stratified menurut label dan per penyewa) menjadi `data_model/train.csv` dan `data_model/test.csv`.
- **Fitur**: hanya informasi yang sudah diketahui saat jatuh tempo (paket, urutan tagihan, lama tinggal, kanal promosi, bulan, riwayat bayar sebelumnya).
- **Anti kebocoran data**: riwayat bayar dibatasi sampai tanggal jatuh tempo, scaler/encoder hanya belajar dari data latih, penyewa yang sama tidak ada di train dan test.
- **Model**: Baseline, Logistic Regression, dan Random Forest dibandingkan dengan metrik yang sama (F1, precision, recall, PR-AUC, ROC-AUC). Pemilihan lewat validasi silang pada data latih.
- **Hasil saat ini**: pada data sintetis, model **belum terbukti** lebih baik daripada menebak acak pada data uji. Gunakan hanya sebagai pengingat tambahan dan latih ulang dengan data asli.

```bash
python scripts/latih_model.py --input folder_data_asli --per 2026-12-02
```

## Format CSV untuk fitur unggah

Tanggal berformat `YYYY-MM-DD`, pemisah koma. `kamar.csv` opsional.

- `sewa.csv`: `id_sewa, nomor_kamar, tanggal_masuk, tanggal_keluar, paket_bulan, kanal_promosi` (`tanggal_keluar` kosong = masih menghuni)
- `pembayaran.csv`: `id_tagihan, id_sewa, jatuh_tempo, tanggal_bayar, nominal` (`tanggal_bayar` kosong = belum dibayar)
- `kamar.csv`: `nomor_kamar, tipe, tarif_bulanan`

## Deploy ke Streamlit Community Cloud

1. Push repo ini ke GitHub.
2. Buka https://share.streamlit.io, pilih **Create app**, lalu pilih repo dan branch.
3. Isi **Main file path** dengan `dashboard/app.py`, klik **Deploy**.

## Menyambungkan ke database aplikasi

Jika `DATABASE_URL` diatur, muncul sumber data **Database aplikasi** (dilindungi password). Tanpa itu dashboard memakai data contoh atau unggahan CSV.

**1. Tim FS** membuat user read-only. Hanya kolom yang dibutuhkan; nama dan nomor WhatsApp tidak termasuk:

```sql
CREATE ROLE ds_readonly LOGIN PASSWORD 'ganti-dengan-password-kuat';
GRANT USAGE ON SCHEMA public TO ds_readonly;
GRANT SELECT (id, room_number, room_type, price_monthly) ON rooms TO ds_readonly;
GRANT SELECT (id, duration_months, promo_source) ON bookings TO ds_readonly;
GRANT SELECT (id, room_id, booking_id, entry_date, exit_date, lease_status, updated_at) ON tenants TO ds_readonly;
GRANT SELECT (bill_code, tenant_id, booking_id, due_date, paid_date, amount, source) ON payments TO ds_readonly;
```

Jika database memakai Row Level Security (umum di Supabase), tambahkan juga policy SELECT untuk role ini.

**2. Tim DS** mengisi secrets: di Streamlit Cloud lewat **Settings > Secrets**, atau lokal di `.streamlit/secrets.toml` (jangan di-commit):

```toml
DATABASE_URL = "postgresql://ds_readonly:PASSWORD@HOST:5432/NAMA_DB?sslmode=require"
DASHBOARD_PASSWORD = "password-untuk-pengelola"
```

Pemetaan kolom ada di `dashboard/db.py`. Data di-cache 60 detik.

## Integrasi ke Dashboard Admin (tim FS)

Setelah di-deploy, isi di `frontend/.env` pada repo FS:

```
VITE_STREAMLIT_DASHBOARD_URL=https://NAMA-APP.streamlit.app/?embed=true
```

Dashboard akan tersemat di `/admin/analytics`. Variabel `VITE_` terbaca publik, jadi isi URL saja, jangan password atau `DATABASE_URL`.
