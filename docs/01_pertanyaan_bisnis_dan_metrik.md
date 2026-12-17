# Pertanyaan Bisnis dan Definisi Metrik

Pengguna utama: pengelola Kost Krisna Aji (10 kamar).

## Pertanyaan bisnis

| No | Pertanyaan | Metrik | Keputusan yang dibantu |
|---|---|---|---|
| 1 | Seberapa penuh kamar kos dari bulan ke bulan? | Okupansi bulanan (%) | Kapan perlu menambah promosi |
| 2 | Berapa pendapatan yang benar-benar masuk? | Pendapatan diterima (Rp) | Pemantauan arus kas |
| 3 | Berapa uang sewa yang belum tertagih, dan seberapa disiplin penyewa membayar? | Total tunggakan (Rp), % dibayar tepat waktu | Penagihan dan jadwal pengingat |
| 4 | Berapa lama kamar kosong sampai terisi lagi, dan dari kanal mana penyewa baru datang? | Median hari kosong, % terisi ≤ 7 hari, penyewa baru per kanal | Waktu mulai promosi dan pilihan kanal |

## Definisi KPI

Semua metrik dihitung untuk periode `[awal, akhir]` (kedua tanggal termasuk). Implementasi: `dashboard/metrics.py`.

| KPI | Rumus | Catatan |
|---|---|---|
| Okupansi (%) | kamar-hari terisi / (jumlah kamar × jumlah hari) × 100 | Kamar dihitung kosong mulai `tanggal_keluar` |
| Pendapatan diterima | Σ `nominal` dengan `tanggal_bayar` di dalam periode | Basis kas. Paket 3 bulan tercatat penuh di bulan dibayar |
| Tunggakan | Σ `nominal` dengan `jatuh_tempo` < akhir dan belum dibayar per akhir | Posisi per tanggal akhir periode |
| Dibayar tepat waktu (%) | tagihan dibayar ≤ `jatuh_tempo` / (tagihan lunas + menunggak) × 100 | Hanya tagihan yang jatuh tempo di dalam periode |
| Status sewa | Terisi bila `tanggal_masuk` ≤ akhir < `tanggal_keluar` (atau keluar kosong) | Posisi per tanggal akhir periode |
| Lama kamar kosong (hari) | `tanggal_masuk` penyewa baru − `tanggal_keluar` penyewa sebelumnya di kamar yang sama | Diatribusikan ke tanggal masuk. Target pengelola: ≤ 7 hari |
| Penyewa baru per kanal | jumlah kontrak dengan `tanggal_masuk` di dalam periode, per `kanal_promosi` | Mengukur volume, bukan efektivitas biaya |
