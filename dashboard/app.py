"""Dashboard Analitik Bisnis Kost Krisna Aji.  Jalankan: streamlit run dashboard/app.py"""
import hmac
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import streamlit as st

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import metrics as m  # noqa: E402
import risiko  # noqa: E402

ROOT = HERE.parent
NAMA = ["kamar", "sewa", "pembayaran"]
MODEL_RISIKO = ROOT / "models" / "model_risiko_telat.joblib"
WARNA = "#2a6f97"
st.set_page_config(page_title="Analitik Kost Krisna Aji", page_icon="🏠", layout="wide")
sns.set_theme(style="whitegrid")


def rupiah(x):
    return "Rp" + f"{x:,.0f}".replace(",", ".")


def rahasia(nama):
    try:
        return os.environ.get(nama) or st.secrets.get(nama)
    except FileNotFoundError:
        return None


@st.cache_data(ttl=60, show_spinner="Mengambil data...")
def dari_database(url):
    import db
    return db.muat(url)


@st.cache_resource
def muat_model():
    import joblib
    return joblib.load(MODEL_RISIKO) if MODEL_RISIKO.exists() else None


def gambar(fig):
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)


st.title("Dashboard Analitik Kost Krisna Aji")

with st.sidebar:
    st.header("Sumber data")
    db_url = rahasia("DATABASE_URL")
    pilihan = (["Database aplikasi"] if db_url else []) + ["Data contoh", "Unggah CSV baru"]
    sumber = st.radio("Pilih data", pilihan, label_visibility="collapsed")
    mentah, info_db = {}, []
    if sumber == "Database aplikasi":
        sandi = rahasia("DASHBOARD_PASSWORD")
        if not sandi:
            st.error("DASHBOARD_PASSWORD belum diatur. Data database tidak ditampilkan tanpa password.")
            st.stop()
        isian = st.text_input("Password dashboard", type="password")
        if not hmac.compare_digest(isian.encode(), str(sandi).encode()):
            st.info("Password salah." if isian else "Masukkan password untuk melihat data.")
            st.stop()
        try:
            mentah, info_db = dari_database(db_url)
        except Exception as e:
            print(f"Gagal membaca database: {type(e).__name__}", file=sys.stderr)
            st.error("Tidak bisa mengambil data dari database. Cek DATABASE_URL dan izin akses.")
            st.stop()
    if sumber == "Unggah CSV baru":
        for n in NAMA:
            f = st.file_uploader(f"{n}.csv" + (" (opsional)" if n == "kamar" else ""), type="csv", key=n)
            if f is not None:
                try:
                    mentah[n] = pd.read_csv(f)
                except Exception:
                    st.error(f"File {n}.csv tidak bisa dibaca. Pastikan formatnya CSV dengan pemisah koma.")
                    st.stop()
        if "sewa" not in mentah or "pembayaran" not in mentah:
            st.info("Unggah sewa.csv dan pembayaran.csv untuk melanjutkan.")
            st.stop()
    for n in NAMA:
        if n not in mentah and (sumber == "Data contoh" or n == "kamar"):
            mentah[n] = pd.read_csv(ROOT / f"{n}.csv")

try:
    data = m.validasi(mentah, boleh_tanpa_baris=sumber == "Database aplikasi")
except m.DataTidakValid as e:
    st.error("Data belum bisa diproses. Perbaiki dulu hal berikut:\n\n" +
             "\n".join(f"- {x}" for x in str(e).splitlines()))
    st.stop()

if sumber == "Data contoh":
    st.warning("Data contoh: riwayat sewa dan pembayaran bersifat **sintetis** (dibuat tim). "
               "Angka di halaman ini belum menggambarkan kondisi usaha sebenarnya.")
    per_default = pd.Timestamp("2026-12-02")
    awal_default = pd.Timestamp("2022-12-01")
else:
    for x in info_db:
        st.warning(x)
    st.success(f"Data berhasil dimuat: {len(data['sewa'])} kontrak sewa, {len(data['pembayaran'])} tagihan.")
    per_default = pd.Timestamp.now(tz="Asia/Jakarta").tz_localize(None).normalize()
    pertama = data["sewa"].tanggal_masuk.min()
    awal_default = per_default if pd.isna(pertama) else min(pertama, per_default)

with st.sidebar:
    st.header("Filter")
    rentang = st.date_input("Periode", (awal_default.date(), per_default.date()),
                            min_value=awal_default.date(),
                            max_value=per_default.date(), key=f"periode_{sumber}")
    if len(rentang) != 2:
        st.info("Pilih tanggal awal dan akhir.")
        st.stop()
    awal, akhir = map(pd.Timestamp, rentang)
    k = data["kamar"]
    tipe = st.multiselect("Tipe kamar", sorted(k.tipe.unique()), default=sorted(k.tipe.unique()))
    opsi = sorted(k.nomor_kamar[k.tipe.isin(tipe)], key=lambda x: (len(x), x))
    nomor = st.multiselect("Nomor kamar", opsi, default=opsi)
    kanal_all = sorted(data["sewa"].kanal_promosi.unique())
    kanal = st.multiselect("Kanal promosi", kanal_all, default=kanal_all,
                           help="Hanya memengaruhi tab Kanal Promosi. Okupansi dihitung dari semua penyewa.")

if not nomor:
    st.info("Tidak ada kamar yang cocok dengan filter. Pilih minimal satu kamar.")
    st.stop()

kf = k[k.nomor_kamar.isin(nomor)]
sf = data["sewa"][data["sewa"].nomor_kamar.isin(nomor)]
bf = data["pembayaran"][data["pembayaran"].id_sewa.isin(sf.id_sewa)]
d = {"kamar": kf, "sewa": sf, "pembayaran": bf}
r = m.ringkasan(d, awal, akhir)

c = st.columns(3)
c[0].metric("Okupansi", f"{r['okupansi']:.1f}%")
c[1].metric("Pendapatan diterima", rupiah(r["pendapatan"]))
c[2].metric(f"Tunggakan per {akhir:%d-%m-%Y}", rupiah(r["tunggakan"]))
c = st.columns(3)
c[0].metric(f"Status sewa per {akhir:%d-%m-%Y}", f"{r['terisi']} terisi / {r['tersedia']} tersedia")
c[1].metric("Dibayar tepat waktu", "-" if r["tepat_waktu"] is None else f"{r['tepat_waktu']:.1f}%")
c[2].metric("Median kamar kosong", "-" if r["median_kosong"] is None else f"{r['median_kosong']:.0f} hari")

t1, t2, t3, t4, t5, t6 = st.tabs(["Okupansi", "Keuangan", "Kamar kosong", "Kanal Promosi", "Rekomendasi",
                                  "Risiko Telat Bayar"])

with t1:
    ob = m.okupansi_bulanan(sf, len(kf), awal, akhir)
    fig, ax = plt.subplots(figsize=(11, 3.8))
    ax.plot(ob.bulan, ob.okupansi, marker="o", ms=4, color=WARNA)
    ax.set(ylabel="Okupansi (%)", ylim=(0, 105), title="Okupansi per bulan")
    ax.set_xticks(range(0, len(ob), max(1, len(ob) // 12)))
    ax.tick_params(axis="x", rotation=45)
    gambar(fig)

with t2:
    pb = m.pendapatan_bulanan(bf, awal, akhir)
    fig, ax = plt.subplots(figsize=(11, 3.8))
    ax.bar(pb.bulan, pb.pendapatan / 1e6, color=WARNA)
    ax.set(ylabel="Juta Rp", title="Pendapatan diterima per bulan (menurut tanggal bayar)")
    ax.set_xticks(range(0, len(pb), max(1, len(pb) // 12)))
    ax.tick_params(axis="x", rotation=45)
    gambar(fig)
    status = m.status_pembayaran(bf, akhir)
    st.subheader("Status tagihan yang jatuh tempo pada periode ini")
    n_status = status[bf.jatuh_tempo.between(awal, akhir)].value_counts()
    st.dataframe(n_status.rename_axis("Status").rename("Jumlah tagihan").reset_index(), hide_index=True)
    st.subheader(f"Perlu ditindaklanjuti (menunggak, atau jatuh tempo ≤ 7 hari dari {akhir:%d-%m-%Y})")
    perlu = (status == "menunggak") | ((status == "belum jatuh tempo") &
             bf.jatuh_tempo.between(akhir, akhir + pd.Timedelta(days=7)))
    tabel = bf[perlu].merge(sf[["id_sewa", "nomor_kamar"]], on="id_sewa")
    if tabel.empty:
        st.info("Tidak ada tagihan yang perlu ditindaklanjuti.")
    else:
        tabel["status"] = status[perlu].values
        tabel["jatuh_tempo"] = tabel.jatuh_tempo.dt.date
        st.dataframe(tabel[["nomor_kamar", "jatuh_tempo", "nominal", "status"]], hide_index=True)

with t3:
    kosong = m.lama_kosong(sf, awal, akhir)
    if kosong.empty:
        st.info("Tidak ada pergantian penyewa pada periode ini.")
    else:
        x = sf.loc[kosong.index].assign(hari=kosong)
        fig, ax = plt.subplots(1, 2, figsize=(12, 3.8))
        sns.histplot(x.hari, bins=12, ax=ax[0], color=WARNA)
        ax[0].set(xlabel="Hari kosong", ylabel="Jumlah kejadian", title="Sebaran lama kamar kosong")
        sns.barplot(data=x, x="nomor_kamar", y="hari", errorbar=None, ax=ax[1], color=WARNA)
        ax[1].set(xlabel="Nomor kamar", ylabel="Rata-rata hari", title="Rata-rata lama kosong per kamar")
        gambar(fig)
        st.metric("Pengisian dalam target ≤ 7 hari", f"{100 * (x.hari <= 7).mean():.1f}%")

with t4:
    baru = sf[sf.tanggal_masuk.between(awal, akhir) & sf.kanal_promosi.isin(kanal)]
    if baru.empty:
        st.info("Tidak ada penyewa baru dari kanal terpilih pada periode ini.")
    else:
        g = baru.groupby("kanal_promosi").size().sort_values()
        fig, ax = plt.subplots(figsize=(9, 3.5))
        ax.barh(g.index, g.values, color=WARNA)
        ax.set(xlabel="Penyewa baru", title="Penyewa baru per kanal promosi")
        gambar(fig)

with t5:
    st.caption("Dibuat otomatis dengan aturan sederhana dari angka pada periode dan kamar terpilih.")
    saran = []
    if r["tunggakan"] > 0:
        saran.append(f"Ada tunggakan {rupiah(r['tunggakan'])}. Hubungi penyewa terkait (lihat tab Keuangan).")
    if r["tepat_waktu"] is not None and r["tepat_waktu"] < 90:
        saran.append(f"Pembayaran tepat waktu {r['tepat_waktu']:.1f}% (di bawah 90%). Kirim pengingat H-7 dan H-3 sebelum jatuh tempo.")
    if r["median_kosong"] is not None and r["median_kosong"] > 7:
        saran.append(f"Median kamar kosong {r['median_kosong']:.0f} hari (target ≤ 7). Tanyakan rencana perpanjangan H-30 dan mulai promosi sebelum kamar kosong.")
    if r["tersedia"] > 0:
        saran.append(f"{r['tersedia']} kamar tersedia per {akhir:%d-%m-%Y}. Prioritaskan di katalog website dan media promosi.")
    if not baru.empty:
        saran.append(f"Kanal dengan penyewa baru terbanyak: {g.index[-1]} ({g.iloc[-1]} dari {len(baru)}). Pertimbangkan menambah usaha di kanal ini.")
    for x in saran or ["Tidak ada hal mendesak pada periode ini."]:
        st.markdown(f"- {x}")

with t6:
    st.caption("Perkiraan tagihan yang berpotensi dibayar terlambat, dari model machine learning "
               "(`scripts/latih_model.py`). Hanya untuk memprioritaskan pengingat, bukan untuk menuduh atau menolak penyewa.")
    paket = muat_model()
    if paket is None:
        st.info("Model belum tersedia. Jalankan `python scripts/latih_model.py` lalu muat ulang halaman.")
    else:
        hari = st.slider("Tagihan yang jatuh tempo dalam (hari ke depan)", 7, 60, 30, key="hari_risiko")
        fitur = risiko.bangun_fitur(data, akhir)
        fitur = fitur[fitur.id_sewa.isin(sf.id_sewa)]
        hasil = risiko.skor(paket["model"], fitur, akhir, akhir + pd.Timedelta(days=hari), paket["ambang"])
        if hasil.empty:
            st.info(f"Tidak ada tagihan belum dibayar yang jatuh tempo dalam {hari} hari setelah {akhir:%d-%m-%Y}.")
        else:
            c = st.columns(2)
            c[0].metric("Tagihan mendatang", len(hasil))
            c[1].metric("Ditandai risiko tinggi", int((hasil.risiko == "Tinggi").sum()))
            tampil = hasil[["nomor_kamar", "id_sewa", "jatuh_tempo", "telat_sebelumnya", "peluang_telat", "risiko"]].copy()
            tampil["jatuh_tempo"] = tampil.jatuh_tempo.dt.date
            tampil["peluang_telat"] = (100 * tampil.peluang_telat).round(0).astype(int)
            st.dataframe(tampil.rename(columns={"nomor_kamar": "Kamar", "id_sewa": "ID sewa", "jatuh_tempo": "Jatuh tempo",
                                                "telat_sebelumnya": "Telat sebelumnya (kali)",
                                                "peluang_telat": "Peluang telat (%)", "risiko": "Risiko"}),
                         hide_index=True)
        st.warning(f"Model terpilih: {paket['nama']}. Dilatih dari data sintetis dan belum terbukti lebih baik daripada "
                   "menebak acak pada data uji (lihat `docs/06_model_prediksi_risiko_telat.md`). "
                   "Latih ulang dengan data asli sebelum dipakai untuk keputusan.")
