# Data untuk tim AI Engineer

`kamar_untuk_ae.csv` dan `kamar_untuk_ae.json` berisi data yang sama, satu baris/objek per kamar. Buat ulang dengan `python scripts/export_ae.py --per YYYY-MM-DD`.

| Kolom | Tipe | Arti |
|---|---|---|
| `nomor_kamar` | int | Nomor kamar, 1-10 |
| `tipe` | string | Tipe kamar (saat ini semua `standar`) |
| `tarif_bulanan` | int | Rupiah per bulan |
| `tarif_per_3_bulan` | int | Rupiah untuk paket 3 bulan |
| `status` | string | `Tersedia` atau `Terisi` |
| `status_per_tanggal` | date | Tanggal acuan status |
| `sumber_tarif` | string | Asal data tarif |
| `sumber_status` | string | Asal data status |

`kamus_data.csv` adalah kamus data seluruh dataset DS (nama kolom, tipe, arti, contoh nilai). Versi baca: `docs/05_kamus_data.md`.

## Cara pakai

- **Tarif** boleh masuk knowledge base RAG (berasal dari pengelola).
- **Status kamar jangan di-embed ke vector store.** Nilainya berubah dan di sini berasal dari data sintetis. Ambil status live dari database/API backend; kolom ini hanya contoh format.
- Fasilitas, aturan kos, dan lokasi tidak ada di dataset DS dan tidak dikarang; ambil dari sumber pemilik.
- Tidak ada data penyewa atau transaksi di ekspor ini.

```python
import json
kamar = json.load(open("data_ae/kamar_untuk_ae.json", encoding="utf-8"))
```
