"""Memeriksa apakah hasil percobaan di komputer ini sama dengan angka acuan (yang dipakai di laporan).

Langkah:  1) python eksperimen/jalankan_eksperimen.py   (menghasilkan hasil/tabel/*.csv)
          2) python eksperimen/periksa_reproduksi.py    (membandingkan dengan eksperimen/acuan/*.csv)

Kolom waktu (waktu_*) tidak dibandingkan karena bergantung pada kecepatan komputer.
Selain itu semua angka harus sama persis."""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACUAN, HASIL = ROOT / "eksperimen" / "acuan", ROOT / "hasil" / "tabel"


def baca(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


total = beda = 0
tabel_beda = []
for ref in sorted(ACUAN.glob("tabel*.csv")):
    uji = HASIL / ref.name
    if not uji.exists():
        print(f"{ref.name:36} TIDAK ADA (jalankan eksperimen/jalankan_eksperimen.py dulu)")
        beda += 1; tabel_beda.append(ref.name)
        continue
    a, b = baca(ref), baca(uji)
    if len(a) != len(b):
        print(f"{ref.name:36} BEDA jumlah baris ({len(a)} vs {len(b)})")
        beda += 1; tabel_beda.append(ref.name)
        continue
    kolom = [c for c in a[0] if not c.startswith("waktu")]
    selisih = [(i + 1, c, a[i][c], b[i][c]) for i in range(len(a)) for c in kolom if a[i][c] != b[i][c]]
    total += len(a) * len(kolom)
    beda += len(selisih)
    if selisih:
        tabel_beda.append(ref.name)
    print(f"{ref.name:36} {'SAMA' if not selisih else 'BEDA pada ' + str(len(selisih)) + ' sel'}")
    for baris, c, x, y in selisih[:3]:
        print(f"    baris {baris}, kolom {c}: acuan={x} | komputer ini={y}")

print(f"\nSel dibandingkan: {total} | berbeda: {beda}")
if tabel_beda:
    print("HASIL: ada perbedaan pada: " + ", ".join(tabel_beda))
    print("Catatan: pencarian, fuzzy, dan solver eksak bersifat deterministik. Bila hanya tabel GA yang berbeda,")
    print("penyebab paling mungkin adalah versi Python/pustaka acak yang berbeda dari yang dipakai untuk acuan.")
    sys.exit(1)
print("HASIL: semua angka sama dengan acuan.")
