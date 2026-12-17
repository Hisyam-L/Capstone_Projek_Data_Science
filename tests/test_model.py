"""Pengujian pelabelan, fitur, pembagian data, dan model risiko telat bayar. Jalankan: python -m pytest tests -v"""
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "dashboard"), str(ROOT / "scripts")]
import buat_kamus_data  # noqa: E402
import latih_model  # noqa: E402
import metrics as m  # noqa: E402
import risiko as r  # noqa: E402

PER = pd.Timestamp("2026-12-02")


@pytest.fixture(scope="module")
def data():
    return m.validasi({n: pd.read_csv(ROOT / f"{n}.csv") for n in m.SKEMA})


@pytest.fixture(scope="module")
def fitur(data):
    return r.bangun_fitur(data, PER)


def mini(bayar):
    """Satu kamar, satu sewa bulanan, tagihan sesuai daftar (jatuh_tempo, tanggal_bayar)."""
    kamar = pd.DataFrame({"nomor_kamar": ["1"], "tipe": ["standar"], "tarif_bulanan": [1_500_000]})
    sewa = pd.DataFrame({"id_sewa": ["S1"], "nomor_kamar": ["1"], "tanggal_masuk": [pd.Timestamp("2026-01-01")],
                         "tanggal_keluar": [pd.NaT], "paket_bulan": [1], "kanal_promosi": ["teman"]})
    b = pd.DataFrame({"id_tagihan": [f"T{i}" for i in range(len(bayar))], "id_sewa": "S1",
                      "jatuh_tempo": pd.to_datetime([x[0] for x in bayar]),
                      "tanggal_bayar": pd.to_datetime([x[1] for x in bayar]), "nominal": 1_500_000})
    return {"kamar": kamar, "sewa": sewa, "pembayaran": b}


# --- Label ---
def test_label_kasus_buatan():
    d = mini([("2026-01-01", "2025-12-30"),   # tepat waktu
              ("2026-02-01", "2026-02-05"),   # terlambat
              ("2026-03-01", None),           # menunggak (sudah lewat per)
              ("2027-01-01", None)])          # belum jatuh tempo
    f = r.bangun_fitur(d, pd.Timestamp("2026-06-01"))
    assert f.telat.iloc[:3].tolist() == [0, 1, 1]
    assert np.isnan(f.telat.iloc[3])


def test_jumlah_label_sama_dengan_status_di_data(fitur):
    b = pd.read_csv(ROOT / "pembayaran.csv")
    assert fitur.telat.notna().sum() == (b.status != "belum jatuh tempo").sum()
    assert fitur.telat.sum() == (b.status == "lunas terlambat").sum()


# --- Tanpa kebocoran data ---
def test_fitur_tidak_memakai_pembayaran_setelah_jatuh_tempo():
    dasar = [("2026-01-01", "2026-01-01"), ("2026-02-01", "2026-02-01"), ("2026-03-01", "2026-03-01")]
    a = r.bangun_fitur(mini(dasar), pd.Timestamp("2026-12-01"))
    # tagihan 1 dibayar telat 20 hari: tagihan 2 (jatuh tempo 1 Feb) belum boleh tahu itu telat 20 hari,
    # tapi sudah boleh tahu bahwa saat itu tagihan 1 masih belum dibayar (tertunggak 31 hari)
    d = mini([("2026-01-01", "2026-01-21")] + dasar[1:])
    b = r.bangun_fitur(d, pd.Timestamp("2026-12-01"))
    assert a.iloc[0][r.FITUR].equals(b.iloc[0][r.FITUR])  # tagihan pertama tidak punya riwayat
    assert b.iloc[1].telat_sebelumnya == 1 and b.iloc[1].maks_telat_sebelumnya == 20  # dibayar tgl 21, sebelum 1 Feb
    d2 = mini([("2026-01-01", "2026-02-10")] + dasar[1:])   # dibayar setelah jatuh tempo tagihan 2
    c = r.bangun_fitur(d2, pd.Timestamp("2026-12-01"))
    assert c.iloc[1].maks_telat_sebelumnya == 31            # hanya 31 hari (sampai 1 Feb), bukan 40


def test_fitur_tidak_berubah_bila_masa_depan_diubah():
    dasar = [("2026-01-01", "2026-01-01"), ("2026-02-01", "2026-02-01"), ("2026-03-01", "2026-03-04")]
    a = r.bangun_fitur(mini(dasar), pd.Timestamp("2026-12-01"))
    d = mini(dasar[:2] + [("2026-03-01", "2026-03-28")])
    b = r.bangun_fitur(d, pd.Timestamp("2026-12-01"))
    assert a.iloc[:3][r.FITUR].equals(b.iloc[:3][r.FITUR])  # hanya label tagihan ke-3 yang berubah (fitur sama)


def test_fitur_tidak_memuat_label_atau_kolom_hasil(fitur):
    assert r.TARGET not in r.FITUR
    assert not {"status", "tanggal_bayar", "rasio_telat", "maks_telat_hari"} & set(r.FITUR)


# --- Pembagian data ---
def test_split_proporsi_stratified_dan_tanpa_tumpang_tindih(fitur):
    train, test = r.bagi_data(fitur)
    assert set(train.id_sewa).isdisjoint(test.id_sewa)
    assert set(train.id_tagihan).isdisjoint(test.id_tagihan)
    assert len(train) + len(test) == fitur.telat.notna().sum()
    assert 0.15 <= len(test) / (len(train) + len(test)) <= 0.25
    assert abs(train.telat.mean() - test.telat.mean()) < 0.06


def test_split_dapat_diulang(fitur):
    a, _ = r.bagi_data(fitur)
    b, _ = r.bagi_data(fitur)
    assert a.id_tagihan.tolist() == b.id_tagihan.tolist()


def test_file_train_test_cocok_dengan_pembagian(fitur):
    train, test = r.bagi_data(fitur)
    assert pd.read_csv(ROOT / "data_model" / "train.csv").id_tagihan.tolist() == train.id_tagihan.tolist()
    assert pd.read_csv(ROOT / "data_model" / "test.csv").id_tagihan.tolist() == test.id_tagihan.tolist()


# --- Pipeline dan model ---
def test_scaler_hanya_belajar_dari_data_latih(fitur):
    train, test = r.bagi_data(fitur)
    mdl = latih_model.pipeline(latih_model.LogisticRegression(max_iter=500)).fit(train[r.FITUR], train.telat)
    skala = mdl.named_steps["pre"].named_transformers_["num"].named_steps["skala"]
    i = r.NUMERIK.index("lama_tinggal_hari")
    assert skala.center_[i] == pytest.approx(train.lama_tinggal_hari.median())
    assert skala.center_[i] != pytest.approx(pd.concat([train, test]).lama_tinggal_hari.median())


def test_pipeline_menangani_kategori_baru_dan_nilai_kosong(fitur):
    train, _ = r.bagi_data(fitur)
    mdl = latih_model.pipeline(latih_model.LogisticRegression(max_iter=500)).fit(train[r.FITUR], train.telat)
    x = train[r.FITUR].head(3).copy()
    x["kanal_promosi"] = "kanal belum pernah ada"
    x["lama_kosong_sebelum_masuk"] = np.nan
    p = mdl.predict_proba(x)[:, 1]
    assert ((p >= 0) & (p <= 1)).all()


def test_model_tersimpan_bisa_dipakai(fitur):
    paket = joblib.load(ROOT / "models" / "model_risiko_telat.joblib")
    assert paket["fitur"] == r.FITUR
    hasil = r.skor(paket["model"], fitur, PER, PER + pd.Timedelta(days=90), paket["ambang"])
    assert not hasil.empty
    assert hasil.telat.isna().all() and (hasil.jatuh_tempo >= PER).all()
    assert hasil.peluang_telat.between(0, 1).all()
    assert hasil.peluang_telat.is_monotonic_decreasing
    assert set(hasil.risiko) <= {"Tinggi", "Rendah"}


def test_metrik_dihitung_benar():
    y = np.array([0, 0, 1, 1])
    k = latih_model.metrik(y, np.array([0.1, 0.6, 0.4, 0.9]))
    assert k["precision"] == pytest.approx(0.5) and k["recall"] == pytest.approx(0.5)
    assert k["f1"] == pytest.approx(0.5) and k["roc_auc"] == pytest.approx(0.75)


# --- Data kosong / tidak lengkap ---
def test_tanpa_tagihan_tidak_error():
    d = mini([("2026-01-01", "2026-01-01")])
    d["pembayaran"] = d["pembayaran"].iloc[0:0]
    f = r.bangun_fitur(d, PER)
    assert f.empty and list(f.columns) == r.KOLOM_ID + r.FITUR + [r.TARGET]


# --- Kamus data ---
def test_kamus_data_menjelaskan_semua_kolom():
    buat_kamus_data.main()
    k = pd.read_csv(ROOT / "data_ae" / "kamus_data.csv")
    assert k.arti.notna().all() and (k.arti.str.len() > 5).all()
    assert {"telat", "id_sewa", "durasi_sewa_hari"} <= set(k.kolom)


# --- Tab dashboard ---
def test_tab_risiko_di_dashboard_tampil_tanpa_error():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "dashboard" / "app.py"), default_timeout=60).run()
    assert not at.exception
    assert "Risiko Telat Bayar" in [t.label for t in at.tabs]
    assert "Tagihan mendatang" in [x.label for x in at.metric]
    assert any("belum terbukti" in w.value for w in at.warning)
