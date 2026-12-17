"""Pengujian sesuai bagian F (DS) pada project plan. Jalankan: python -m pytest tests -v"""
import json
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "dashboard"), str(ROOT / "scripts")]
import clean_data  # noqa: E402
import export_ae  # noqa: E402
import metrics as m  # noqa: E402

AWAL, AKHIR = pd.Timestamp("2022-12-01"), pd.Timestamp("2026-12-02")


def mentah():
    return {n: pd.read_csv(ROOT / f"{n}.csv") for n in m.SKEMA}


@pytest.fixture
def data():
    return m.validasi(mentah())


# --- Validasi KPI: dibandingkan dengan hitungan manual yang ditulis terpisah ---
@pytest.mark.parametrize("a,z", [(date(2022, 12, 1), date(2026, 12, 2)),
                                 (date(2024, 1, 1), date(2024, 12, 31)),
                                 (date(2026, 11, 1), date(2026, 11, 30))])
def test_okupansi_sama_dengan_hitung_per_hari(data, a, z):
    terisi = 0
    for r in mentah()["sewa"].itertuples():
        masuk = date.fromisoformat(r.tanggal_masuk)
        keluar = date.fromisoformat(r.tanggal_keluar) if isinstance(r.tanggal_keluar, str) else date.max
        terisi += sum(masuk <= a + timedelta(i) < keluar for i in range((z - a).days + 1))
    acuan = 100 * terisi / (10 * ((z - a).days + 1))
    assert m.okupansi(data["sewa"], 10, pd.Timestamp(a), pd.Timestamp(z)) == pytest.approx(acuan)


@pytest.mark.parametrize("a,z", [("2022-12-01", "2026-12-02"), ("2025-01-01", "2025-12-31")])
def test_pendapatan_sama_dengan_hitung_manual(data, a, z):
    acuan = sum(r.nominal for r in mentah()["pembayaran"].itertuples()
                if isinstance(r.tanggal_bayar, str) and a <= r.tanggal_bayar <= z)
    a, z = pd.Timestamp(a), pd.Timestamp(z)
    assert m.ringkasan(data, a, z)["pendapatan"] == acuan
    assert m.pendapatan_bulanan(data["pembayaran"], a, z).pendapatan.sum() == acuan


def test_tunggakan():
    b = pd.DataFrame({"jatuh_tempo": pd.to_datetime(["2026-01-01", "2026-01-01", "2026-01-01", "2026-03-01"]),
                      "tanggal_bayar": pd.to_datetime(["2025-12-31", "2026-01-10", None, None])})
    assert list(m.status_pembayaran(b, pd.Timestamp("2026-02-01"))) == [
        "lunas tepat waktu", "lunas terlambat", "menunggak", "belum jatuh tempo"]


# --- Validasi skema unggahan ---
@pytest.mark.parametrize("rusak,pesan", [
    (lambda d: d.__setitem__("sewa", d["sewa"].drop(columns="tanggal_masuk")), "kolom tidak ditemukan"),
    (lambda d: d["sewa"].__setitem__("tanggal_masuk", "kemarin"), "YYYY-MM-DD"),
    (lambda d: d["pembayaran"].__setitem__("nominal", "sejuta"), "angka"),
    (lambda d: d["pembayaran"].__setitem__("id_sewa", "X999"), "tidak terdaftar"),
    (lambda d: d["sewa"].__setitem__("tanggal_keluar", None), "bertumpukan"),
    (lambda d: d.__setitem__("sewa", d["sewa"].iloc[0:0]), "tidak ada baris"),
])
def test_data_rusak_ditolak(rusak, pesan):
    d = mentah()
    rusak(d)
    with pytest.raises(m.DataTidakValid, match=pesan):
        m.validasi(d)


# --- Cleaning & ekspor ---
def test_skrip_cleaning_sama_dengan_hasil_notebook():
    hasil = clean_data.bersihkan(*mentah().values(), AKHIR).reset_index(drop=True)
    pd.testing.assert_frame_equal(hasil, pd.read_csv(ROOT / "kost_krisna_aji_clean.csv"),
                                  check_dtype=False, atol=1e-8)


def test_ekspor_ae():
    out = export_ae.susun(mentah()["kamar"], mentah()["sewa"], AKHIR)
    assert len(out) == 10 and not out.isna().any().any()
    assert not any("penyewa" in c or "id_sewa" in c for c in out.columns)
    assert json.loads((ROOT / "data_ae" / "kamar_untuk_ae.json").read_text()) == out.to_dict("records")


# --- Dashboard ---
def app():
    return AppTest.from_file(str(ROOT / "dashboard" / "app.py"), default_timeout=60).run()


def test_dashboard_terbuka():
    at = app()
    assert not at.exception and len(at.metric) >= 6


def test_filter_periode():
    at = app()
    lama = at.metric[1].value
    at.date_input[0].set_value((date(2025, 1, 1), date(2025, 12, 31))).run()
    assert not at.exception and at.metric[1].value != lama


def test_filter_kamar():
    at = app()
    lama = at.metric[1].value
    at.multiselect[1].set_value(["4"]).run()
    assert not at.exception and at.metric[1].value != lama


def test_filter_tipe_kosong():
    at = app()
    at.multiselect[0].set_value([]).run()
    assert not at.exception and any("minimal satu kamar" in x.value for x in at.info)


def test_mode_unggah_tanpa_file():
    at = app()
    at.radio[0].set_value("Unggah CSV baru").run()
    assert not at.exception and any("Unggah sewa.csv" in x.value for x in at.info)
