"""Pelabelan, feature engineering, pembagian data, dan pelatihan model risiko keterlambatan bayar.

Pakai:  python scripts/latih_model.py
        python scripts/latih_model.py --input folder_csv --per 2026-12-02
Butuh kamar.csv, sewa.csv, pembayaran.csv di folder --input.

Hasil:
  data_model/train.csv, data_model/test.csv     dataset berlabel (80% / 20%)
  models/model_risiko_telat.joblib              model terbaik (dilatih ulang pada seluruh data berlabel)
  models/metrik_model.json                      metrik, tabel perbandingan, parameter
  docs/06_model_prediksi_risiko_telat.md        laporan model
"""
import argparse
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, f1_score, precision_score,
                             recall_score, roc_auc_score)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, RobustScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dashboard"))
import metrics as m  # noqa: E402
import risiko as r  # noqa: E402

AMBANG = 0.5
SEED_CV = (0, 1, 2)


def pipeline(estimator):
    """Seluruh preprocessing ada di dalam pipeline, jadi imputer/scaler/encoder hanya belajar dari data latih."""
    pre = ColumnTransformer([
        ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("skala", RobustScaler())]), r.NUMERIK),
        ("kat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), r.KATEGORI),
        ("bin", "passthrough", r.BINER),
    ])
    return Pipeline([("pre", pre), ("model", estimator)])


def kandidat():
    return {
        "Baseline (selalu tepat waktu)": pipeline(DummyClassifier(strategy="most_frequent")),
        "Logistic Regression": pipeline(LogisticRegression(class_weight="balanced", max_iter=1000, random_state=r.SEED)),
        "Random Forest": pipeline(RandomForestClassifier(
            n_estimators=300, max_depth=5, min_samples_leaf=5, class_weight="balanced_subsample",
            random_state=r.SEED, n_jobs=-1)),
    }


def metrik(y, p, ambang=AMBANG):
    yh = (p >= ambang).astype(int)
    return {
        "f1": f1_score(y, yh, zero_division=0),
        "precision": precision_score(y, yh, zero_division=0),
        "recall": recall_score(y, yh, zero_division=0),
        "pr_auc": average_precision_score(y, p),
        "roc_auc": roc_auc_score(y, p) if len(set(y)) > 1 else float("nan"),
    }


def proba(model, X):
    return model.predict_proba(X)[:, 1]


def validasi_silang(train):
    """5-fold stratified + per penyewa, diulang 3 kali dengan pengacakan berbeda. Hanya memakai data train."""
    X, y, g = train[r.FITUR], train[r.TARGET].astype(int), train.id_sewa
    hasil = {}
    for nama in kandidat():
        baris = []
        for seed in SEED_CV:
            for i_tr, i_va in StratifiedGroupKFold(5, shuffle=True, random_state=seed).split(X, y, g):
                mdl = kandidat()[nama].fit(X.iloc[i_tr], y.iloc[i_tr])
                baris.append(metrik(y.iloc[i_va], proba(mdl, X.iloc[i_va])))
        hasil[nama] = pd.DataFrame(baris).mean().to_dict()
    return pd.DataFrame(hasil).T


def uji(train, test):
    X_tr, y_tr = train[r.FITUR], train[r.TARGET].astype(int)
    X_te, y_te = test[r.FITUR], test[r.TARGET].astype(int)
    baris, model_latih = {}, {}
    for nama, mdl in kandidat().items():
        mdl.fit(X_tr, y_tr)
        model_latih[nama] = mdl
        baris[nama] = metrik(y_te, proba(mdl, X_te))
    return pd.DataFrame(baris).T, model_latih


def tabel_md(df, kolom=("f1", "precision", "recall", "pr_auc", "roc_auc")):
    kepala = "| Model | " + " | ".join(k.upper().replace("_", "-") for k in kolom) + " |"
    garis = "|---|" + "---|" * len(kolom)
    isi = [f"| {n} | " + " | ".join(f"{row[k]:.3f}" for k in kolom) + " |" for n, row in df.iterrows()]
    return "\n".join([kepala, garis] + isi)


def laporan(info, cv, ujian, penting, terbaik):
    prev_te, prev_tr = info["prevalensi_test"], info["prevalensi_train"]
    ap_uji, ap_cv = ujian.loc[terbaik, "pr_auc"], cv.loc[terbaik, "pr_auc"]
    lemah = ap_uji < prev_te * 1.25
    if not lemah:
        tafsir = (f"PR-AUC model terbaik pada data uji ({ap_uji:.3f}) di atas proporsi tagihan terlambat ({prev_te:.3f}), "
                  "jadi model menangkap pola yang lebih baik daripada menebak acak. Ukuran data uji kecil, "
                  "sehingga angka ini masih perlu dikonfirmasi dengan data asli.")
    elif ap_cv >= prev_tr * 1.25:
        tafsir = (f"Hasilnya tidak konsisten. Pada validasi silang PR-AUC ({ap_cv:.3f}) sedikit di atas proporsi tagihan "
                  f"terlambat ({prev_tr:.3f}), tetapi pada data uji ({ap_uji:.3f}) tidak lebih baik daripada menebak acak "
                  f"({prev_te:.3f}). Kemampuan memprediksi **belum terbukti**. Gunakan sebagai pengingat tambahan saja, "
                  "bukan sebagai dasar keputusan.")
    else:
        tafsir = (f"PR-AUC model terbaik ({ap_uji:.3f}) hampir sama dengan proporsi tagihan terlambat pada data uji "
                  f"({prev_te:.3f}), yaitu hasil yang diperoleh jika menebak acak. Artinya, dengan data saat ini "
                  "model **belum menunjukkan kemampuan memprediksi** yang berarti. Gunakan sebagai pengingat "
                  "tambahan saja, bukan sebagai dasar keputusan.")
    catatan_fitur = ("\nPenurunan yang sangat kecil seperti ini tidak boleh ditafsirkan sebagai pola bisnis, karena "
                     "modelnya sendiri belum terbukti bisa memprediksi.\n" if lemah else "")
    top = "\n".join(f"| {f} | {v:.3f} |" for f, v in penting.items())
    return f"""# Model Prediksi Risiko Keterlambatan Pembayaran

Dibuat otomatis oleh `scripts/latih_model.py` pada {info['dibuat']}. Jangan diedit manual; jalankan ulang skrip.

## Tujuan dan label

Memperkirakan apakah suatu tagihan sewa akan dibayar **terlambat** (setelah jatuh tempo), supaya pengelola bisa
mengingatkan penyewa lebih dulu. Satu baris data = satu tagihan.

- Label `telat` = 1 jika `tanggal_bayar > jatuh_tempo`, atau belum dibayar padahal jatuh tempo sudah lewat per {info['per']}.
- Tagihan yang jatuh temponya belum tiba dan belum dibayar tidak diberi label (dipakai untuk prediksi, bukan latihan).

## Data dan pembagian

| Keterangan | Nilai |
|---|---|
| Tagihan berlabel | {info['n_total']} (terlambat: {info['n_telat']} = {100 * info['prevalensi']:.1f}%) |
| Data latih | {info['n_train']} tagihan ({100 * info['prevalensi_train']:.1f}% terlambat) |
| Data uji | {info['n_test']} tagihan ({100 * prev_te:.1f}% terlambat) |
| Cara membagi | 80/20, stratified menurut label, dan satu penyewa (`id_sewa`) tidak terpecah ke dua sisi (`StratifiedGroupKFold`, seed {r.SEED}) |

## Fitur (semua diketahui saat jatuh tempo)

`paket_bulan`, `tagihan_ke`, `lama_tinggal_hari`, `lama_kosong_sebelum_masuk`, `is_penyewa_pertama`, `is_tagihan_pertama`,
`bulan_sin`, `bulan_cos`, `awal_semester`, `kanal_promosi`, `tipe_kamar`, serta riwayat tagihan sebelumnya pada sewa yang sama:
`telat_sebelumnya`, `rasio_telat_sebelumnya`, `rata2_selisih_sebelumnya`, `maks_telat_sebelumnya`.
Definisi lengkap ada di `docs/05_kamus_data.md`.

## Pencegahan kebocoran data (data leakage)

1. Riwayat pembayaran hanya memakai pembayaran yang sudah terjadi sampai tanggal jatuh tempo tagihan yang diprediksi.
   Tagihan sebelumnya yang belum dibayar pada saat itu dihitung terlambat sebanyak hari yang sudah lewat.
2. Fitur agregat per penyewa dari `kost_krisna_aji_clean.csv` (mis. `rasio_telat`, `maks_telat_hari`) **tidak dipakai**,
   karena dihitung dari seluruh tagihan penyewa, termasuk tagihan yang sedang diprediksi.
3. Imputasi, scaling, dan encoding berada di dalam `Pipeline`, jadi hanya belajar dari data latih.
4. Penyewa yang sama tidak muncul di data latih dan uji sekaligus.
5. Pemilihan model memakai validasi silang pada data latih saja. Data uji dipakai satu kali untuk pelaporan.

## Perbandingan model

Validasi silang pada data latih (5-fold x {len(SEED_CV)} ulangan, rata-rata):

{tabel_md(cv)}

Data uji (model dilatih pada data latih, ambang keputusan {AMBANG}):

{tabel_md(ujian)}

Metrik yang sama dipakai untuk semua model. Akurasi tidak dipakai karena model "selalu tepat waktu" saja sudah
mencapai akurasi {100 * (1 - prev_te):.0f}% pada data uji tetapi tidak menemukan satu pun tagihan terlambat (recall 0).

**Model terpilih: {terbaik}**, karena PR-AUC validasi silang tertinggi di antara model non-baseline
({cv.loc[terbaik, 'pr_auc']:.3f}). PR-AUC dipilih sebagai kriteria karena kelas terlambat jarang dan nilainya tidak
bergantung pada ambang keputusan.

## Fitur paling berpengaruh ({terbaik}, permutation importance pada data uji, penurunan PR-AUC)

| Fitur | Penurunan |
|---|---|
{top}
{catatan_fitur}
## Kesimpulan dan keterbatasan

{tafsir}

- Riwayat sewa dan pembayaran bersifat **sintetis**. Generator (`buat_data_sintetis.py`) menentukan keterlambatan
  secara acak per tagihan dan tidak memodelkan kebiasaan bayar tiap penyewa, sehingga pola yang bisa dipelajari terbatas.
- Data uji hanya {info['n_test']} tagihan ({info['n_telat_test']} terlambat), jadi metrik mudah berubah bila pembagian data berubah.
- Model perlu dilatih ulang (`python scripts/latih_model.py --input folder_data_asli`) setelah pengelola mengisi data asli.
- Ambang {AMBANG} dengan `class_weight` seimbang membuat model lebih banyak menandai "risiko tinggi" (recall naik, precision turun).
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", type=Path, default=ROOT)
    ap.add_argument("--per", type=pd.Timestamp, default=pd.Timestamp("2026-12-02"))
    a = ap.parse_args()

    data = m.validasi({n: pd.read_csv(a.input / f"{n}.csv") for n in m.SKEMA})
    fitur = r.bangun_fitur(data, a.per)
    train, test = r.bagi_data(fitur)
    (ROOT / "data_model").mkdir(exist_ok=True)
    train.to_csv(ROOT / "data_model" / "train.csv", index=False)
    test.to_csv(ROOT / "data_model" / "test.csv", index=False)
    berlabel = pd.concat([train, test], ignore_index=True)

    cv = validasi_silang(train)
    ujian, model_latih = uji(train, test)
    terbaik = cv.drop(index="Baseline (selalu tepat waktu)").pr_auc.idxmax()

    X_te, y_te = test[r.FITUR], test[r.TARGET].astype(int)
    pi = permutation_importance(model_latih[terbaik], X_te, y_te, scoring="average_precision",
                                n_repeats=30, random_state=r.SEED)
    penting = pd.Series(pi.importances_mean, index=r.FITUR).sort_values(ascending=False).head(5)

    final = kandidat()[terbaik].fit(berlabel[r.FITUR], berlabel[r.TARGET].astype(int))
    (ROOT / "models").mkdir(exist_ok=True)
    joblib.dump({"model": final, "fitur": r.FITUR, "ambang": AMBANG, "nama": terbaik}, ROOT / "models" / "model_risiko_telat.joblib")

    info = dict(
        dibuat=pd.Timestamp.now(tz="Asia/Jakarta").strftime("%d-%m-%Y"), per=a.per.date().isoformat(),
        n_total=len(berlabel), n_train=len(train), n_test=len(test),
        n_telat=int(berlabel.telat.sum()), n_telat_test=int(test.telat.sum()),
        prevalensi=berlabel.telat.mean(), prevalensi_train=train.telat.mean(), prevalensi_test=test.telat.mean())
    (ROOT / "models" / "metrik_model.json").write_text(json.dumps({
        "model_terpilih": terbaik, "ambang": AMBANG, "per": info["per"], "info": {k: (float(v) if isinstance(v, (np.floating, float)) else v) for k, v in info.items()},
        "validasi_silang": cv.round(4).to_dict("index"), "data_uji": ujian.round(4).to_dict("index"),
        "fitur_penting": penting.round(4).to_dict()}, indent=2, ensure_ascii=False), encoding="utf-8")
    (ROOT / "docs" / "06_model_prediksi_risiko_telat.md").write_text(laporan(info, cv, ujian, penting, terbaik), encoding="utf-8")

    print(f"Berlabel {len(berlabel)} tagihan | train {len(train)} | test {len(test)} | terlambat {info['prevalensi']:.1%}")
    print("\nValidasi silang (train):\n", cv.round(3))
    print("\nData uji:\n", ujian.round(3))
    print(f"\nModel terpilih: {terbaik}")


if __name__ == "__main__":
    main()
