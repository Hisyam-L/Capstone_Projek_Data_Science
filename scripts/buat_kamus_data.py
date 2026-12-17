"""Membuat kamus data (data dictionary) seluruh dataset DS.

Pakai:  python scripts/buat_kamus_data.py
Hasil:  docs/05_kamus_data.md dan data_ae/kamus_data.csv
Skrip berhenti jika ada kolom di CSV yang belum dijelaskan, atau penjelasan untuk kolom yang sudah tidak ada,
jadi kamus selalu cocok dengan datanya. Contoh nilai diambil otomatis dari baris pertama yang terisi.
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

TABEL = {
    "kamar.csv": ("Sumber", "Satu baris per kamar.", {
        "nomor_kamar": "Nomor kamar (1 sampai 10).",
        "tipe": "Tipe kamar. Saat ini semua `standar`.",
        "tarif_bulanan": "Tarif sewa per bulan (Rp). Data asli dari pengelola.",
        "tarif_per_3_bulan": "Tarif paket 3 bulan (Rp). Data asli dari pengelola.",
        "sumber": "Asal data baris ini.",
    }),
    "sewa.csv": ("Sumber", "Satu baris per kontrak sewa (satu penyewa menempati satu kamar).", {
        "id_sewa": "ID kontrak sewa (kunci utama).",
        "id_penyewa": "ID penyewa samaran. Tidak memuat nama atau kontak.",
        "nomor_kamar": "Kamar yang disewa (mengacu ke `kamar.csv`).",
        "tanggal_masuk": "Tanggal penyewa mulai menempati kamar.",
        "tanggal_keluar": "Tanggal penyewa keluar. Kosong berarti masih menghuni pada tanggal cutoff.",
        "paket_bulan": "Panjang satu periode sewa/tagihan dalam bulan (1 atau 3).",
        "kanal_promosi": "Dari mana penyewa tahu kos ini (teman, media sosial, google maps, lewat depan kos).",
        "sumber": "Asal data baris ini (sintetis atau asli).",
        "masuk_dari_data_asli": "True jika tanggal masuk berasal dari kejadian nyata yang dilaporkan pengelola.",
        "keluar_dari_data_asli": "True jika tanggal keluar berasal dari kejadian nyata yang dilaporkan pengelola.",
    }),
    "pembayaran.csv": ("Sumber", "Satu baris per tagihan sewa.", {
        "id_tagihan": "ID tagihan (kunci utama).",
        "id_sewa": "Kontrak sewa pemilik tagihan (mengacu ke `sewa.csv`).",
        "jatuh_tempo": "Tanggal jatuh tempo tagihan.",
        "tanggal_bayar": "Tanggal tagihan dibayar. Kosong berarti belum dibayar.",
        "nominal": "Jumlah tagihan (Rp).",
        "status": "`lunas tepat waktu`, `lunas terlambat`, `menunggak`, atau `belum jatuh tempo` (per tanggal cutoff).",
        "sumber": "Asal data baris ini.",
    }),
    "kost_krisna_aji_clean.csv": ("Turunan", "Satu baris per kontrak sewa, skala asli, hasil cleaning dan feature engineering "
                                  "(`scripts/clean_data.py`). Cocok untuk model berbasis pohon.", {
        "id_sewa": "ID kontrak sewa.",
        "nomor_kamar": "Kamar yang disewa.",
        "paket_bulan": "Panjang periode sewa dalam bulan (1 atau 3).",
        "kanal_promosi": "Kanal promosi penyewa.",
        "masuk_dari_data_asli": "1 jika tanggal masuk berasal dari data asli pengelola, selain itu 0.",
        "keluar_dari_data_asli": "1 jika tanggal keluar berasal dari data asli pengelola, selain itu 0.",
        "durasi_sewa_hari": "Lama tinggal dalam hari. Untuk penyewa aktif dihitung sampai tanggal cutoff.",
        "is_aktif": "1 jika masih menghuni pada tanggal cutoff (tanggal keluar kosong).",
        "is_penyewa_pertama": "1 jika penghuni pertama kamar tersebut (tidak ada penyewa sebelumnya).",
        "lama_kosong_imputed": "Hari kamar kosong sebelum penyewa ini masuk. Penghuni pertama diisi median.",
        "kuartal_masuk": "Kuartal tanggal masuk (1 sampai 4).",
        "bulan_sin": "Sinus bulan masuk, sin(2 pi bulan / 12). Menjaga Desember dekat dengan Januari.",
        "bulan_cos": "Kosinus bulan masuk, cos(2 pi bulan / 12).",
        "tarif_bulanan": "Tarif sewa per bulan kamar tersebut (Rp).",
        "tarif_per_3_bulan": "Tarif paket 3 bulan kamar tersebut (Rp).",
        "total_tagihan": "Jumlah tagihan yang terbentuk untuk kontrak ini.",
        "total_tagihan_lunas": "Jumlah tagihan yang sudah dibayar.",
        "total_nominal_bayar": "Total uang yang sudah dibayar penyewa (Rp).",
        "rata2_selisih_bayar": "Rata-rata (tanggal bayar - jatuh tempo) dalam hari. Negatif = bayar lebih awal.",
        "maks_telat_hari": "Selisih hari terbesar (tanggal bayar - jatuh tempo) pada kontrak ini.",
        "rasio_telat": "Proporsi tagihan yang `lunas terlambat` (0 sampai 1).",
        "durasi_sewa_hari_yj": "`durasi_sewa_hari` setelah transformasi Yeo-Johnson (mengurangi kemiringan).",
        "total_nominal_bayar_yj": "`total_nominal_bayar` setelah transformasi Yeo-Johnson.",
        "rata2_selisih_bayar_yj": "`rata2_selisih_bayar` setelah transformasi Yeo-Johnson.",
        "maks_telat_hari_yj": "`maks_telat_hari` setelah transformasi Yeo-Johnson.",
    }),
    "kost_krisna_aji_preprocessed_ready.csv": ("Turunan", "Satu baris per kontrak sewa, sudah di-scaling dan di-encode "
                                               "(RobustScaler + one-hot). Cocok untuk model linear/berbasis jarak. "
                                               "Perhatian: scaler dilatih pada seluruh data, jadi jangan dipakai langsung "
                                               "untuk evaluasi model (lihat `data_model/` untuk data yang sudah dibagi).", {
        "id_sewa": "ID kontrak sewa.",
        "paket_bulan": "`paket_bulan` setelah RobustScaler.",
        "kuartal_masuk": "`kuartal_masuk` setelah RobustScaler.",
        "lama_kosong_imputed": "`lama_kosong_imputed` setelah RobustScaler.",
        "bulan_sin": "`bulan_sin` setelah RobustScaler.",
        "bulan_cos": "`bulan_cos` setelah RobustScaler.",
        "total_tagihan": "`total_tagihan` setelah RobustScaler.",
        "total_tagihan_lunas": "`total_tagihan_lunas` setelah RobustScaler.",
        "rasio_telat": "`rasio_telat` setelah RobustScaler.",
        "durasi_sewa_hari_yj": "`durasi_sewa_hari_yj` setelah RobustScaler.",
        "total_nominal_bayar_yj": "`total_nominal_bayar_yj` setelah RobustScaler.",
        "rata2_selisih_bayar_yj": "`rata2_selisih_bayar_yj` setelah RobustScaler.",
        "maks_telat_hari_yj": "`maks_telat_hari_yj` setelah RobustScaler.",
        "kanal_promosi_lewat depan kos": "One-hot: 1 jika kanal promosi = lewat depan kos. Kategori acuan: google maps.",
        "kanal_promosi_media sosial": "One-hot: 1 jika kanal promosi = media sosial.",
        "kanal_promosi_teman": "One-hot: 1 jika kanal promosi = teman.",
        "is_aktif": "1 jika masih menghuni pada tanggal cutoff.",
        "is_penyewa_pertama": "1 jika penghuni pertama kamar tersebut.",
        "masuk_dari_data_asli": "1 jika tanggal masuk berasal dari data asli pengelola.",
        "keluar_dari_data_asli": "1 jika tanggal keluar berasal dari data asli pengelola.",
    }),
    "data_model/train.csv": ("Model", "Satu baris per tagihan berlabel (80% untuk latihan). `data_model/test.csv` berstruktur sama "
                             "(20% untuk uji). Dibuat oleh `scripts/latih_model.py`. Semua fitur hanya memakai informasi "
                             "yang sudah diketahui pada tanggal jatuh tempo.", {
        "id_tagihan": "ID tagihan.",
        "id_sewa": "Kontrak sewa pemilik tagihan. Dipakai untuk memastikan satu penyewa tidak terpecah ke train dan test.",
        "nomor_kamar": "Kamar yang disewa. Tidak dipakai sebagai fitur model.",
        "jatuh_tempo": "Tanggal jatuh tempo tagihan. Tidak dipakai sebagai fitur model.",
        "paket_bulan": "Panjang periode sewa dalam bulan (1 atau 3).",
        "tagihan_ke": "Urutan tagihan ini dalam kontrak sewanya (1 = tagihan pertama).",
        "lama_tinggal_hari": "Hari dari tanggal masuk sampai jatuh tempo tagihan ini.",
        "lama_kosong_sebelum_masuk": "Hari kamar kosong sebelum penyewa ini masuk. Kosong untuk penghuni pertama (diimputasi median di dalam pipeline).",
        "bulan_sin": "Sinus bulan jatuh tempo.",
        "bulan_cos": "Kosinus bulan jatuh tempo.",
        "telat_sebelumnya": "Jumlah tagihan sebelumnya pada kontrak yang sama yang terlambat, sebagaimana diketahui saat jatuh tempo.",
        "rasio_telat_sebelumnya": "Proporsi tagihan sebelumnya yang terlambat (0 jika belum ada tagihan sebelumnya).",
        "rata2_selisih_sebelumnya": "Rata-rata selisih hari bayar (bayar - jatuh tempo) tagihan sebelumnya. 0 jika belum ada.",
        "maks_telat_sebelumnya": "Selisih hari terbesar tagihan sebelumnya. 0 jika belum ada.",
        "is_penyewa_pertama": "1 jika penghuni pertama kamar tersebut.",
        "is_tagihan_pertama": "1 jika ini tagihan pertama pada kontrak.",
        "awal_semester": "1 jika bulan jatuh tempo Januari, Februari, Agustus, atau September (periode masuk kuliah).",
        "kanal_promosi": "Kanal promosi penyewa.",
        "tipe_kamar": "Tipe kamar.",
        "telat": "Label/target. 1 = dibayar setelah jatuh tempo atau belum dibayar padahal sudah lewat jatuh tempo, 0 = tepat waktu.",
    }),
}


def tipe(s):
    s = s.dropna()
    if s.empty:
        return "kosong"
    if pd.api.types.is_bool_dtype(s) or set(s.astype(str).unique()) <= {"True", "False"}:
        return "boolean"
    if pd.api.types.is_integer_dtype(s):
        return "integer"
    if pd.api.types.is_float_dtype(s):
        return "float"
    return "date (YYYY-MM-DD)" if s.astype(str).str.fullmatch(r"\d{4}-\d{2}-\d{2}").all() else "string"


def contoh(s):
    s = s.dropna()
    if s.empty:
        return ""
    v = s.iloc[0]
    return f"{v:.3f}".rstrip("0").rstrip(".") if isinstance(v, float) and v != int(v) else str(int(v) if isinstance(v, float) else v)


def main():
    baris, ringkas = [], []
    for berkas, (jenis, ket, desk) in TABEL.items():
        df = pd.read_csv(ROOT / berkas)
        tanpa, berlebih = set(df.columns) - set(desk), set(desk) - set(df.columns)
        if tanpa or berlebih:
            raise SystemExit(f"{berkas}: kolom belum dijelaskan {sorted(tanpa)}; penjelasan tanpa kolom {sorted(berlebih)}")
        ringkas.append((berkas, jenis, ket, len(df), len(df.columns)))
        for c in df.columns:
            baris.append(dict(berkas=berkas, kolom=c, tipe=tipe(df[c]), arti=desk[c], contoh=contoh(df[c]),
                              nilai_kosong=int(df[c].isna().sum())))
    kamus = pd.DataFrame(baris)
    kamus.to_csv(ROOT / "data_ae" / "kamus_data.csv", index=False)

    md = ["# Kamus Data", "",
          "Dibuat otomatis oleh `scripts/buat_kamus_data.py`; jangan diedit manual. Riwayat sewa dan pembayaran bersifat **sintetis**, "
          "kecuali kolom yang ditandai asli dari pengelola. Kolom `contoh` diambil dari baris pertama yang terisi.", ""]
    for berkas, jenis, ket, n, k in ringkas:
        md += [f"## `{berkas}`", "", f"{ket} ({n} baris, {k} kolom)", "",
               "| Kolom | Tipe | Arti | Contoh | Kosong |", "|---|---|---|---|---|"]
        for r in kamus[kamus.berkas == berkas].itertuples():
            md.append(f"| `{r.kolom}` | {r.tipe} | {r.arti} | {r.contoh} | {r.nilai_kosong} |")
        md.append("")
    (ROOT / "docs" / "05_kamus_data.md").write_text("\n".join(md), encoding="utf-8")
    print(f"Kamus data: {len(kamus)} kolom dari {len(ringkas)} berkas -> docs/05_kamus_data.md, data_ae/kamus_data.csv")


if __name__ == "__main__":
    main()
