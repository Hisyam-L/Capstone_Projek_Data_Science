"""Data cleaning + feature engineering Kost Krisna Aji (versi skrip dari notebook).

Pakai:  python scripts/clean_data.py
        python scripts/clean_data.py --input folder_csv --output folder_hasil --cutoff 2026-12-02
Butuh kamar.csv, sewa.csv, pembayaran.csv di folder --input.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, RobustScaler

ROOT = Path(__file__).resolve().parents[1]
SKEWED = ["durasi_sewa_hari", "total_nominal_bayar", "rata2_selisih_bayar", "maks_telat_hari"]


def bersihkan(kamar, sewa, bayar, cutoff):
    sewa, bayar = sewa.copy(), bayar.copy()
    for c in ["tanggal_masuk", "tanggal_keluar"]:
        sewa[c] = pd.to_datetime(sewa[c])
    for c in ["jatuh_tempo", "tanggal_bayar"]:
        bayar[c] = pd.to_datetime(bayar[c])
    if not set(sewa.nomor_kamar) <= set(kamar.nomor_kamar):
        raise ValueError("sewa.csv memuat nomor_kamar yang tidak ada di kamar.csv")
    if not set(bayar.id_sewa) <= set(sewa.id_sewa):
        raise ValueError("pembayaran.csv memuat id_sewa yang tidak ada di sewa.csv")

    s = sewa.sort_values(["nomor_kamar", "tanggal_masuk"]).reset_index(drop=True)
    s["durasi_sewa_hari"] = (s.tanggal_keluar.fillna(cutoff) - s.tanggal_masuk).dt.days
    kosong = (s.tanggal_masuk - s.groupby("nomor_kamar").tanggal_keluar.shift(1)).dt.days
    s["is_aktif"] = s.tanggal_keluar.isna().astype(int)
    s["is_penyewa_pertama"] = kosong.isna().astype(int)
    s["lama_kosong_imputed"] = kosong.fillna(kosong.median())
    bulan = s.tanggal_masuk.dt.month
    s["kuartal_masuk"] = s.tanggal_masuk.dt.quarter
    s["bulan_sin"] = np.sin(2 * np.pi * bulan / 12)
    s["bulan_cos"] = np.cos(2 * np.pi * bulan / 12)

    bayar["selisih"] = (bayar.tanggal_bayar - bayar.jatuh_tempo).dt.days
    bayar["telat"] = (bayar.status == "lunas terlambat").astype(int)
    bayar["lunas"] = bayar.tanggal_bayar.notna().astype(int)
    bayar["dibayar"] = bayar.nominal * bayar.lunas
    agg = bayar.groupby("id_sewa").agg(
        total_tagihan=("id_tagihan", "count"), total_tagihan_lunas=("lunas", "sum"),
        total_nominal_bayar=("dibayar", "sum"), rata2_selisih_bayar=("selisih", "mean"),
        maks_telat_hari=("selisih", "max"), rasio_telat=("telat", "mean")).reset_index()

    m = s.merge(kamar[["nomor_kamar", "tarif_bulanan", "tarif_per_3_bulan"]], on="nomor_kamar",
                how="left").merge(agg, on="id_sewa", how="left")
    m = m.drop(columns=["id_penyewa", "tanggal_masuk", "tanggal_keluar", "sumber"])
    m[["masuk_dari_data_asli", "keluar_dari_data_asli"]] = m[
        ["masuk_dari_data_asli", "keluar_dari_data_asli"]].astype(int)
    order = ["id_sewa", "nomor_kamar", "paket_bulan", "kanal_promosi", "masuk_dari_data_asli",
             "keluar_dari_data_asli", "durasi_sewa_hari", "is_aktif", "is_penyewa_pertama",
             "lama_kosong_imputed", "kuartal_masuk", "bulan_sin", "bulan_cos", "tarif_bulanan",
             "tarif_per_3_bulan", "total_tagihan", "total_tagihan_lunas", "total_nominal_bayar",
             "rata2_selisih_bayar", "maks_telat_hari", "rasio_telat"]
    m = m[order]
    for c in SKEWED:
        m[f"{c}_yj"] = stats.yeojohnson(m[c])[0]
    return m


def siap_model(clean):
    num = ["paket_bulan", "kuartal_masuk", "lama_kosong_imputed", "bulan_sin", "bulan_cos",
           "total_tagihan", "total_tagihan_lunas", "rasio_telat"] + [f"{c}_yj" for c in SKEWED]
    biner = ["is_aktif", "is_penyewa_pertama", "masuk_dari_data_asli", "keluar_dari_data_asli"]
    ct = ColumnTransformer([
        ("num", RobustScaler(), num),
        ("cat", OneHotEncoder(drop="first", sparse_output=False), ["kanal_promosi"]),
        ("bin", "passthrough", biner)])
    x = ct.fit_transform(clean)
    kolom = num + list(ct.named_transformers_["cat"].get_feature_names_out(["kanal_promosi"])) + biner
    return pd.DataFrame(x, columns=kolom, index=clean.id_sewa)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", type=Path, default=ROOT)
    ap.add_argument("--output", type=Path, default=ROOT)
    ap.add_argument("--cutoff", type=pd.Timestamp, default=pd.Timestamp("2026-12-02"))
    a = ap.parse_args()
    a.output.mkdir(parents=True, exist_ok=True)
    clean = bersihkan(*(pd.read_csv(a.input / f"{n}.csv") for n in ["kamar", "sewa", "pembayaran"]), a.cutoff)
    clean.to_csv(a.output / "kost_krisna_aji_clean.csv", index=False)
    siap_model(clean).to_csv(a.output / "kost_krisna_aji_preprocessed_ready.csv")
    print(f"Selesai: {len(clean)} baris -> {a.output}")
