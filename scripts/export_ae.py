"""Ekspor data kamar untuk tim AI Engineer (RAG chatbot). Tanpa data penyewa/keuangan.

Pakai: python scripts/export_ae.py [--per 2026-12-02]
Hasil: data_ae/kamar_untuk_ae.csv dan data_ae/kamar_untuk_ae.json
"""
import argparse
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def susun(kamar, sewa, per):
    masuk, keluar = pd.to_datetime(sewa.tanggal_masuk), pd.to_datetime(sewa.tanggal_keluar)
    terisi = set(sewa.nomor_kamar[(masuk <= per) & (keluar.isna() | (keluar > per))])
    out = kamar[["nomor_kamar", "tipe", "tarif_bulanan", "tarif_per_3_bulan"]].copy()
    out["status"] = ["Terisi" if k in terisi else "Tersedia" for k in out.nomor_kamar]
    out["status_per_tanggal"] = per.date().isoformat()
    out["sumber_tarif"] = kamar.sumber
    out["sumber_status"] = "sintetis (contoh; status live harus dari database aplikasi)"
    out = out.sort_values("nomor_kamar").reset_index(drop=True)
    if out.isna().any().any() or out.nomor_kamar.duplicated().any():
        raise ValueError("Hasil ekspor memuat nilai kosong atau nomor kamar ganda")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--per", type=pd.Timestamp, default=pd.Timestamp("2026-12-02"))
    per = ap.parse_args().per
    out = susun(pd.read_csv(ROOT / "kamar.csv"), pd.read_csv(ROOT / "sewa.csv"), per)
    d = ROOT / "data_ae"
    d.mkdir(exist_ok=True)
    out.to_csv(d / "kamar_untuk_ae.csv", index=False)
    (d / "kamar_untuk_ae.json").write_text(
        json.dumps(out.to_dict("records"), indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Selesai: {len(out)} kamar -> {d}")
