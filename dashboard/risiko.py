"""Fitur, label, pembagian data, dan prediksi risiko keterlambatan bayar. Tanpa Streamlit, supaya mudah diuji.

Unit data = satu tagihan (baris pembayaran.csv).
Label   : telat = 1 jika dibayar setelah jatuh tempo, atau belum dibayar padahal sudah lewat jatuh tempo.
Fitur   : hanya informasi yang sudah diketahui pada saat jatuh tempo (anti kebocoran data).
"""
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

SEED = 42
KOLOM_ID = ["id_tagihan", "id_sewa", "nomor_kamar", "jatuh_tempo"]
KATEGORI = ["kanal_promosi", "tipe_kamar"]
BINER = ["is_penyewa_pertama", "is_tagihan_pertama", "awal_semester"]
NUMERIK = ["paket_bulan", "tagihan_ke", "lama_tinggal_hari", "lama_kosong_sebelum_masuk",
           "bulan_sin", "bulan_cos", "telat_sebelumnya", "rasio_telat_sebelumnya",
           "rata2_selisih_sebelumnya", "maks_telat_sebelumnya"]
FITUR = NUMERIK + BINER + KATEGORI
TARGET = "telat"
AWAL_SEMESTER = {1, 2, 8, 9}


def _riwayat(jt, bayar_prev, jt_prev, asof):
    """Selisih hari bayar tagihan sebelumnya, sebagaimana diketahui pada tanggal asof.

    Tagihan yang belum dibayar pada asof dihitung terlambat sebanyak (asof - jatuh tempo) hari.
    Pembayaran setelah asof tidak boleh dipakai (itu informasi masa depan).
    """
    ada = bayar_prev.notna() & (bayar_prev <= asof)
    efektif = bayar_prev.where(ada, asof)
    return (efektif - jt_prev).dt.days


def bangun_fitur(data, per):
    """data: dict kamar/sewa/pembayaran bertipe benar (hasil metrics.validasi). per: tanggal acuan.

    Mengembalikan DataFrame satu baris per tagihan, kolom KOLOM_ID + FITUR + telat
    (telat = NaN untuk tagihan yang belum bisa dinilai, yaitu tagihan mendatang).
    """
    per = pd.Timestamp(per)
    kamar, sewa, bayar = data["kamar"], data["sewa"], data["pembayaran"]
    if bayar.empty:  # mis. database baru yang belum punya tagihan
        return pd.DataFrame(columns=KOLOM_ID + FITUR + [TARGET])
    s = sewa.sort_values(["nomor_kamar", "tanggal_masuk"]).copy()
    s["lama_kosong_sebelum_masuk"] = (s.tanggal_masuk - s.groupby("nomor_kamar").tanggal_keluar.shift(1)).dt.days
    s["is_penyewa_pertama"] = s.lama_kosong_sebelum_masuk.isna().astype(int)
    s = s.merge(kamar[["nomor_kamar", "tipe"]].rename(columns={"tipe": "tipe_kamar"}), on="nomor_kamar", how="left")
    cols_s = ["id_sewa", "nomor_kamar", "tanggal_masuk", "paket_bulan", "kanal_promosi", "tipe_kamar",
              "lama_kosong_sebelum_masuk", "is_penyewa_pertama"]

    b = bayar.merge(s[cols_s], on="id_sewa", how="left").sort_values(["id_sewa", "jatuh_tempo"]).reset_index(drop=True)
    b["tagihan_ke"] = b.groupby("id_sewa").cumcount() + 1
    b["is_tagihan_pertama"] = (b.tagihan_ke == 1).astype(int)
    b["lama_tinggal_hari"] = (b.jatuh_tempo - b.tanggal_masuk).dt.days
    bulan = b.jatuh_tempo.dt.month
    b["bulan_sin"] = np.sin(2 * np.pi * bulan / 12)
    b["bulan_cos"] = np.cos(2 * np.pi * bulan / 12)
    b["awal_semester"] = bulan.isin(AWAL_SEMESTER).astype(int)

    # Riwayat pembayaran tagihan sebelumnya pada sewa yang sama, dibatasi sampai min(jatuh tempo, per)
    hasil = []
    for _, g in b.groupby("id_sewa", sort=False):
        for i, r in enumerate(g.itertuples()):
            asof = min(r.jatuh_tempo, per)
            prev = g.iloc[:i]
            if prev.empty:
                hasil.append((0, 0.0, 0.0, 0.0))
                continue
            sel = _riwayat(r.jatuh_tempo, prev.tanggal_bayar, prev.jatuh_tempo, asof)
            telat = sel > 0
            hasil.append((int(telat.sum()), float(telat.mean()), float(sel.mean()), float(sel.max())))
    b[["telat_sebelumnya", "rasio_telat_sebelumnya", "rata2_selisih_sebelumnya", "maks_telat_sebelumnya"]] = hasil
    b["telat_sebelumnya"] = b.telat_sebelumnya.astype(int)

    # Label: hanya untuk tagihan yang hasilnya sudah diketahui pada tanggal per
    sudah_bayar = b.tanggal_bayar.notna() & (b.tanggal_bayar <= per)
    b[TARGET] = np.where(sudah_bayar, (b.tanggal_bayar > b.jatuh_tempo).astype(float),
                         np.where(b.jatuh_tempo < per, 1.0, np.nan))
    b["tipe_kamar"] = b.tipe_kamar.fillna("tidak diketahui")
    return b[KOLOM_ID + FITUR + [TARGET]]


def bagi_data(df, uji=0.2, seed=SEED):
    """Bagi tagihan berlabel jadi train/test: stratified menurut label dan satu penyewa (id_sewa) tidak
    terpecah ke dua sisi, supaya riwayat penyewa yang sama tidak bocor ke data uji."""
    d = df[df[TARGET].notna()].reset_index(drop=True)
    d[TARGET] = d[TARGET].astype(int)
    k = round(1 / uji)
    sgk = StratifiedGroupKFold(n_splits=k, shuffle=True, random_state=seed)
    idx_train, idx_test = next(sgk.split(d, d[TARGET].astype(int), groups=d.id_sewa))
    return d.iloc[idx_train].reset_index(drop=True), d.iloc[idx_test].reset_index(drop=True)


def skor(model, fitur, mulai, sampai, ambang=0.5):
    """Prediksi risiko untuk tagihan belum dibayar yang jatuh tempo pada [mulai, sampai]."""
    ada = fitur[fitur[TARGET].isna() & fitur.jatuh_tempo.between(mulai, sampai)].copy()
    if ada.empty:
        return ada.assign(peluang_telat=[], risiko=[])
    ada["peluang_telat"] = model.predict_proba(ada[FITUR])[:, 1]
    ada["risiko"] = np.where(ada.peluang_telat >= ambang, "Tinggi", "Rendah")
    return ada.sort_values("peluang_telat", ascending=False)
