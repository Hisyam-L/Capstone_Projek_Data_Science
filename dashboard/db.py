"""Membaca data dashboard dari database PostgreSQL aplikasi (skema tim FS). Read-only.

Nama dan nomor WhatsApp penyewa sengaja tidak diambil.
"""
import pandas as pd
import psycopg

QUERY = {
    "kamar": """
        SELECT room_number AS nomor_kamar, room_type AS tipe, price_monthly AS tarif_bulanan
        FROM rooms""",
    "sewa": """
        SELECT t.id::text AS id_sewa, r.room_number AS nomor_kamar,
               t.entry_date::text AS tanggal_masuk,
               COALESCE(t.exit_date,
                        CASE WHEN t.lease_status = 'ENDED'
                             THEN GREATEST(t.entry_date, (t.updated_at AT TIME ZONE 'Asia/Jakarta')::date)
                        END)::text AS tanggal_keluar,
               COALESCE(b.duration_months, 1) AS paket_bulan,
               COALESCE(b.promo_source, 'Tidak diketahui') AS kanal_promosi
        FROM tenants t
        JOIN rooms r ON r.id = t.room_id
        LEFT JOIN bookings b ON b.id = t.booking_id""",
    "pembayaran": """
        SELECT p.bill_code AS id_tagihan, x.id::text AS id_sewa,
               p.due_date::text AS jatuh_tempo, p.paid_date::text AS tanggal_bayar,
               p.amount AS nominal, p.source
        FROM payments p
        LEFT JOIN LATERAL (
            SELECT t.id FROM tenants t
            WHERE t.id = p.tenant_id OR (p.tenant_id IS NULL AND t.booking_id = p.booking_id)
            ORDER BY t.entry_date LIMIT 1) x ON TRUE""",
}


def muat(url):
    """Mengembalikan (dict tabel, daftar peringatan)."""
    hasil = {}
    with psycopg.connect(url, connect_timeout=15) as conn:
        conn.read_only = True
        conn.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
        for nama, q in QUERY.items():
            cur = conn.execute(q)
            hasil[nama] = pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])
    info = []
    b = hasil["pembayaran"]
    yatim = b.id_sewa.isna()
    if yatim.any():
        info.append(f"{yatim.sum()} tagihan tidak terhubung ke penyewa mana pun dan tidak ikut dihitung.")
    contoh = (b.source[~yatim] == "sintetis").sum()
    if contoh:
        info.append(f"{contoh} tagihan bertanda source = 'sintetis'. Cek apakah itu data seed.")
    hasil["pembayaran"] = b[~yatim].drop(columns="source").reset_index(drop=True)
    return hasil, info
