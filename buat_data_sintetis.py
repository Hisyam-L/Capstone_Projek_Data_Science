"""Generator data historis SINTETIS Kost Krisna Aji. Semua angka di ASUMSI boleh diubah."""
import random
from datetime import date, timedelta
import pandas as pd
from dateutil.relativedelta import relativedelta

SEED = 42
MULAI, CUTOFF = date(2022, 12, 1), date(2026, 12, 2)
JUMLAH_KAMAR = 10                                  # asli (FAQ)
TARIF = {1: 1_500_000, 3: 3 * 1_400_000}           # asli (FAQ)
KEJADIAN_ASLI = {3: (date(2026, 11, 20), date(2026, 11, 24)),   # (kosong, terisi)
                 6: (date(2026, 11, 1), date(2026, 11, 11))}

# ---------------- ASUMSI (bukan data pengelola) ----------------
P_PAKET_3 = 0.25
P_KELUAR = {1: 0.12, 3: 0.30}                      # peluang keluar saat kontrak habis
LAMA_KOSONG = (1, 21, 7)                           # min, maks, paling sering (hari)
PENGALI_BULAN = {1: 0.8, 8: 0.5, 9: 0.7}           # <1 = bulan ramai, cepat terisi
P_BAYAR = [((-3, 0), 0.85), ((1, 7), 0.12), ((8, 30), 0.03)]    # selisih hari dari jatuh tempo
KANAL = {"teman": 0.40, "media sosial": 0.30, "google maps": 0.20, "lewat depan kos": 0.10}


def pilih(r, opsi):
    return r.choices([o for o, _ in opsi], [w for _, w in opsi])[0]


def paket(r):
    return 3 if r.random() < P_PAKET_3 else 1


def kosong(r, tgl):
    lo, hi, modus = LAMA_KOSONG
    return max(1, round(r.triangular(lo, hi, modus) * PENGALI_BULAN.get(tgl.month, 1)))


def maju(r, masuk):
    """Rangkaian penyewa dari tanggal masuk sampai CUTOFF."""
    hasil = []
    while masuk < CUTOFF:
        p, n = paket(r), 1
        while True:
            akhir = masuk + relativedelta(months=p * n)
            if akhir >= CUTOFF:                    # masih menghuni
                return hasil + [(masuk, None, p, n)]
            if r.random() < P_KELUAR[p]:
                break
            n += 1
        hasil.append((masuk, akhir, p, n))
        masuk = akhir + timedelta(days=kosong(r, akhir))
    return hasil


def mundur(r, keluar):
    """Riwayat yang disusun mundur supaya berakhir tepat di tanggal kosong asli."""
    hasil = []
    while keluar > MULAI:
        p, n = paket(r), 1
        while r.random() >= P_KELUAR[p]:
            n += 1
        masuk = keluar - relativedelta(months=p * n)
        hasil.append((masuk, keluar, p, n))
        keluar = masuk - timedelta(days=kosong(r, masuk))
    return hasil[::-1]


def buat(seed=SEED):
    r = random.Random(seed)
    sewa, bayar = [], []
    for kamar in range(1, JUMLAH_KAMAR + 1):
        if kamar in KEJADIAN_ASLI:
            k, t = KEJADIAN_ASLI[kamar]
            riwayat = mundur(r, k) + maju(r, t)
        else:
            riwayat = maju(r, MULAI - timedelta(days=r.randint(0, 60)))
        for masuk, keluar, p, n in riwayat:
            if keluar and keluar <= MULAI:
                continue
            sid = f"S{len(sewa) + 1:03d}"
            asli = kamar in KEJADIAN_ASLI
            sewa.append(dict(
                id_sewa=sid, id_penyewa=f"P{len(sewa) + 1:03d}", nomor_kamar=kamar,
                tanggal_masuk=masuk, tanggal_keluar=keluar, paket_bulan=p,
                kanal_promosi=pilih(r, list(KANAL.items())), sumber="sintetis",
                masuk_dari_data_asli=asli and masuk == KEJADIAN_ASLI[kamar][1],
                keluar_dari_data_asli=asli and keluar == KEJADIAN_ASLI[kamar][0]))
            # penyewa aktif: n periode berjalan + 1 tagihan berikutnya untuk pengingat
            for i in range(n + (keluar is None)):
                tempo = masuk + relativedelta(months=p * i)
                if tempo + relativedelta(months=p) <= MULAI:
                    continue
                tgl = tempo + timedelta(days=r.randint(*pilih(r, P_BAYAR)))
                if tempo > CUTOFF:
                    tgl, status = None, "belum jatuh tempo"
                elif tgl > CUTOFF:
                    tgl, status = None, "menunggak" if tempo < CUTOFF else "belum jatuh tempo"
                else:
                    status = "lunas tepat waktu" if tgl <= tempo else "lunas terlambat"
                bayar.append(dict(id_tagihan=f"T{len(bayar) + 1:04d}", id_sewa=sid,
                                  jatuh_tempo=tempo, tanggal_bayar=tgl, nominal=TARIF[p],
                                  status=status, sumber="sintetis"))
    return pd.DataFrame(sewa), pd.DataFrame(bayar)


def okupansi(sewa):
    terisi = sum((min(s.tanggal_keluar if pd.notna(s.tanggal_keluar) else CUTOFF, CUTOFF)
                  - max(s.tanggal_masuk, MULAI)).days for s in sewa.itertuples()
                 if s.tanggal_masuk < CUTOFF)
    return terisi / (JUMLAH_KAMAR * (CUTOFF - MULAI).days)


def periksa(sewa):
    for kamar, g in sewa.groupby("nomor_kamar"):
        g = g.sort_values("tanggal_masuk")
        for a, b in zip(g.itertuples(), g.iloc[1:].itertuples()):
            assert pd.notna(a.tanggal_keluar) and a.tanggal_keluar < b.tanggal_masuk, f"tumpang tindih kamar {kamar}"
    for kamar, (k, t) in KEJADIAN_ASLI.items():
        g = sewa[sewa.nomor_kamar == kamar]
        assert (g.tanggal_keluar == k).any() and (g.tanggal_masuk == t).any(), f"kejadian asli kamar {kamar} hilang"


if __name__ == "__main__":
    sewa, bayar = buat()
    periksa(sewa)
    pd.DataFrame([dict(nomor_kamar=i, tipe="standar", tarif_bulanan=TARIF[1], tarif_per_3_bulan=TARIF[3],
                       sumber="asli (pengelola)") for i in range(1, JUMLAH_KAMAR + 1)]).to_csv("kamar.csv", index=False)
    sewa.to_csv("sewa.csv", index=False)
    bayar.to_csv("pembayaran.csv", index=False)

    semua = []
    for s in range(200):
        x, _ = buat(s)
        periksa(x)
        semua.append(okupansi(x))
    q = pd.Series(semua)
    print(f"sewa: {len(sewa)} baris, tagihan: {len(bayar)} baris")
    print(f"okupansi seed {SEED}: {okupansi(sewa):.1%}")
    print(f"200 seed: median {q.median():.1%}, rentang 90% {q.quantile(.05):.1%} - {q.quantile(.95):.1%}")
    print(bayar.status.value_counts().to_string())
    print("porsi paket 3 bulan:", f"{(sewa.paket_bulan == 3).mean():.0%}")
