"""Validasi skema dan perhitungan KPI. Tanpa Streamlit, supaya mudah diuji."""
import pandas as pd

SKEMA = {
    "kamar": ["nomor_kamar", "tipe", "tarif_bulanan"],
    "sewa": ["id_sewa", "nomor_kamar", "tanggal_masuk", "tanggal_keluar", "paket_bulan", "kanal_promosi"],
    "pembayaran": ["id_tagihan", "id_sewa", "jatuh_tempo", "tanggal_bayar", "nominal"],
}
TANGGAL = {"sewa": ["tanggal_masuk", "tanggal_keluar"], "pembayaran": ["jatuh_tempo", "tanggal_bayar"]}
ANGKA = {"kamar": ["tarif_bulanan"], "sewa": ["paket_bulan"], "pembayaran": ["nominal"]}
BOLEH_KOSONG = {"tanggal_keluar", "tanggal_bayar"}


class DataTidakValid(ValueError):
    pass


def validasi(mentah, boleh_tanpa_baris=False):
    """dict nama -> DataFrame. Mengembalikan salinan bertipe benar, atau raise DataTidakValid."""
    hasil, err = {}, []
    for nama, wajib in SKEMA.items():
        df = mentah[nama].copy()
        hilang = [c for c in wajib if c not in df.columns]
        if hilang:
            err.append(f"{nama}.csv: kolom tidak ditemukan: {', '.join(hilang)}")
            continue
        if df.empty and not (boleh_tanpa_baris and nama != "kamar"):
            err.append(f"{nama}.csv: tidak ada baris data")
            continue
        for c in wajib:
            if c not in BOLEH_KOSONG and df[c].isna().any():
                err.append(f"{nama}.csv: kolom {c} punya sel kosong")
        for c in TANGGAL.get(nama, []):
            t = pd.to_datetime(df[c], format="%Y-%m-%d", errors="coerce")
            if (t.isna() & df[c].notna()).any():
                err.append(f"{nama}.csv: kolom {c} harus berformat YYYY-MM-DD (contoh 2026-12-31)")
            df[c] = t
        for c in ANGKA[nama]:
            n = pd.to_numeric(df[c], errors="coerce")
            if (n.isna() & df[c].notna()).any() or (n < 0).any():
                err.append(f"{nama}.csv: kolom {c} harus berisi angka tidak negatif")
            df[c] = n
        if "nomor_kamar" in df:  # nomor kamar boleh teks, mis. "A1"
            df["nomor_kamar"] = df["nomor_kamar"].astype(str).str.strip()
        hasil[nama] = df
    if err:
        raise DataTidakValid("\n".join(err))
    k, s, b = hasil["kamar"], hasil["sewa"], hasil["pembayaran"]
    for df, c, nama in [(k, "nomor_kamar", "kamar"), (s, "id_sewa", "sewa"), (b, "id_tagihan", "pembayaran")]:
        if df[c].duplicated().any():
            err.append(f"{nama}.csv: ada {c} yang ganda")
    if not set(s.nomor_kamar) <= set(k.nomor_kamar):
        err.append("sewa.csv: ada nomor_kamar yang tidak terdaftar di kamar.csv")
    if not set(b.id_sewa) <= set(s.id_sewa):
        err.append("pembayaran.csv: ada id_sewa yang tidak terdaftar di sewa.csv")
    if (s.tanggal_keluar < s.tanggal_masuk).any():
        err.append("sewa.csv: ada tanggal_keluar yang lebih awal dari tanggal_masuk")
    urut = s.sort_values(["nomor_kamar", "tanggal_masuk"])
    g = urut.groupby("nomor_kamar")
    ada_lanjutan = g.cumcount(ascending=False) > 0
    berikut = g.tanggal_masuk.shift(-1)
    if (ada_lanjutan & (urut.tanggal_keluar.isna() | (urut.tanggal_keluar > berikut))).any():
        err.append("sewa.csv: ada dua penyewa di kamar yang sama pada waktu yang bertumpukan")
    if err:
        raise DataTidakValid("\n".join(err))
    return hasil


def okupansi(sewa, n_kamar, awal, akhir):
    """Persen kamar-hari terisi pada [awal, akhir] inklusif. tanggal_keluar dihitung sudah kosong."""
    batas = akhir + pd.Timedelta(days=1)
    mulai = sewa.tanggal_masuk.clip(lower=awal)
    selesai = sewa.tanggal_keluar.fillna(batas).clip(upper=batas)
    hari = (selesai - mulai).dt.days.clip(lower=0).sum()
    total = n_kamar * (batas - awal).days
    return 100 * hari / total if total else 0.0


def okupansi_bulanan(sewa, n_kamar, awal, akhir):
    baris = []
    for p in pd.period_range(awal, akhir, freq="M"):
        a, z = max(p.start_time, awal), min(p.end_time.normalize(), akhir)
        baris.append({"bulan": str(p), "okupansi": okupansi(sewa, n_kamar, a, z)})
    return pd.DataFrame(baris)


def pendapatan_bulanan(bayar, awal, akhir):
    x = bayar[bayar.tanggal_bayar.between(awal, akhir)]
    s = x.groupby(x.tanggal_bayar.dt.to_period("M")).nominal.sum()
    s = s.reindex(pd.period_range(awal, akhir, freq="M"), fill_value=0)
    return pd.DataFrame({"bulan": s.index.astype(str), "pendapatan": s.values})


def status_pembayaran(bayar, per):
    """Status dihitung ulang dari tanggal, per tanggal acuan."""
    lunas = bayar.tanggal_bayar.notna() & (bayar.tanggal_bayar <= per)
    st = pd.Series("belum jatuh tempo", index=bayar.index)
    st[~lunas & (bayar.jatuh_tempo < per)] = "menunggak"
    st[lunas & (bayar.tanggal_bayar <= bayar.jatuh_tempo)] = "lunas tepat waktu"
    st[lunas & (bayar.tanggal_bayar > bayar.jatuh_tempo)] = "lunas terlambat"
    return st


def lama_kosong(sewa, awal, akhir):
    s = sewa.sort_values(["nomor_kamar", "tanggal_masuk"])
    hari = (s.tanggal_masuk - s.groupby("nomor_kamar").tanggal_keluar.shift(1)).dt.days
    return hari[s.tanggal_masuk.between(awal, akhir)].dropna()


def ringkasan(d, awal, akhir):
    k, s, b = d["kamar"], d["sewa"], d["pembayaran"]
    st = status_pembayaran(b, akhir)
    dibayar = b.tanggal_bayar.between(awal, akhir)
    tagihan = b.jatuh_tempo.between(awal, akhir)
    selesai = st[tagihan].isin(["lunas tepat waktu", "lunas terlambat", "menunggak"])
    aktif = (s.tanggal_masuk <= akhir) & (s.tanggal_keluar.isna() | (s.tanggal_keluar > akhir))
    kosong = lama_kosong(s, awal, akhir)
    return {
        "okupansi": okupansi(s, len(k), awal, akhir),
        "pendapatan": float(b.nominal[dibayar].sum()),
        "tunggakan": float(b.nominal[st == "menunggak"].sum()),
        "terisi": int(aktif.sum()), "tersedia": int(len(k) - aktif.sum()),
        "tepat_waktu": 100 * (st[tagihan] == "lunas tepat waktu").sum() / selesai.sum() if selesai.sum() else None,
        "median_kosong": float(kosong.median()) if len(kosong) else None,
    }
