# DC-Patrol: Robot Patroli Data Center

Simulasi agen cerdas berupa robot yang berpatroli di sebuah data center, memeriksa rak-rak server, dan memutuskan
**rak mana yang didahulukan** serta **lewat jalur mana**. Program ini memadukan algoritma pencarian jalur
(BFS, Greedy Best-First, A\*), logika fuzzy, dan Genetic Algorithm dalam satu sistem.

Dibuat untuk Tugas Besar Praktikum Kecerdasan Buatan, Telkom University Surabaya.

![Contoh hasil: rute robot, prioritas fuzzy, dan konvergensi GA](hasil/gambar/contoh_misi_normal.png)

## Daftar Isi
- [Tentang program](#tentang-program)
- [Cara kerja agen](#cara-kerja-agen)
- [Lingkungan simulasi](#lingkungan-simulasi)
- [Struktur proyek](#struktur-proyek)
- [Persyaratan dan instalasi](#persyaratan-dan-instalasi)
- [Cara menjalankan](#cara-menjalankan)
- [Konfigurasi](#konfigurasi)
- [Menjalankan eksperimen](#menjalankan-eksperimen)
- [Pemecahan masalah](#pemecahan-masalah)
- [Informasi tugas](#informasi-tugas)

## Tentang program
Robot masuk dari pintu data center, lalu harus memeriksa 10 rak server (diberi label **A-J**). Tidak semua lorong sama:
ada lorong bersih, lorong berkabel, dan zona panas yang berbahaya. Urgensi tiap rak juga tidak tegas karena bergantung pada
suhu dan beban CPU. Program ini adalah **simulasi**, bukan game: robot bergerak sendiri mengikuti keputusan algoritma,
sedangkan pengguna dapat mengubah kondisi (pilihan algoritma, data sensor, rintangan) dan melihat keputusan robot berubah.

## Cara kerja agen
Setiap kali misi dijalankan, agen melewati tiga tahap:

**1. Menilai urgensi rak (logika fuzzy).**
Pembacaan sensor tiap rak (suhu 18-50 °C dan beban CPU 0-100%) diubah menjadi *prioritas* 0-100 oleh sistem fuzzy Mamdani:
dua masukan, masing-masing tiga himpunan (Dingin/Normal/Panas dan Rendah/Sedang/Tinggi), sembilan aturan,
defuzzifikasi *centroid*. Rak yang panas dan sibuk mendapat prioritas tinggi.

**2. Mencari jalur (BFS, Greedy, atau A\*).**
Untuk semua pasangan titik (awal + 10 rak), agen mencari jalur di grid dengan gerak empat arah. Biaya satu langkah adalah
biaya sel yang dimasuki. Tiga algoritma tersedia dan bisa dipilih pengguna:

| Algoritma | Cara kerja singkat |
|---|---|
| BFS | Melebar level demi level; menemukan jumlah langkah paling sedikit, tetapi tidak memperhitungkan biaya sel. |
| Greedy Best-First | Selalu memilih simpul yang tampak paling dekat ke tujuan (hanya heuristik). Cepat, tetapi tidak menjamin biaya terendah. |
| A\* | Memakai biaya yang sudah ditempuh + estimasi sisa jarak. Dengan heuristik Manhattan x biaya sel terkecil (admissible), jalurnya optimal. |

Setiap pencarian melaporkan jalur, jumlah langkah, total biaya, jumlah simpul yang diperiksa, dan waktu eksekusi.

**3. Menentukan urutan kunjungan (Genetic Algorithm).**
Urutan 10 rak dicari sebagai permutasi dengan fitness (diminimalkan)

```
F = alpha * T + beta * sum( (prioritas_i / 100) * t_i )
```

dengan `T` total biaya perjalanan, `t_i` biaya kumulatif sampai rak ke-`i`, dan prioritas dari fuzzy. Artinya robot berusaha
menghemat perjalanan sekaligus tidak terlambat memeriksa rak yang mendesak. GA memakai seleksi turnamen,
*order crossover* (selalu menghasilkan permutasi valid), mutasi (swap/inversi/insertion), dan elitism.

Hasil akhirnya adalah rute lengkap dari titik awal melewati semua rak, yang digambar di peta.

## Lingkungan simulasi
- Grid **20 x 20**; gerak empat arah.
- Tiga tingkat biaya sel: lorong bersih **1**, lorong berkabel **3**, zona panas **5**. Rak dan dinding adalah rintangan.
- Satu titik awal `S` dan 10 rak tujuan `A`-`J`.
- Dua skenario sensor siap pakai: `normal` dan `darurat_panas` (pendingin zona bawah gagal, sehingga rak F-J panas dan sibuk).

Warna di peta: biru = titik awal, hijau = rak, kuning = berkabel, merah = zona panas, hitam = rintangan.

## Struktur proyek
```
dc-patrol/
├── main.py                        program utama (menu interaktif dan CLI)
├── requirements.txt               daftar pustaka
├── config/
│   └── config.json                peta, biaya sel, skenario sensor, himpunan/aturan fuzzy, parameter GA
├── dcpatrol/                      kode inti
│   ├── environment.py             memuat dan memvalidasi peta
│   ├── search.py                  BFS, Greedy, A*
│   ├── fuzzy.py                   sistem fuzzy Mamdani
│   ├── ga.py                      Genetic Algorithm, brute force, solver eksak (Held-Karp)
│   ├── pipeline.py                alur terpadu: fuzzy -> pencarian -> GA -> rute
│   └── visual.py                  visualisasi Matplotlib dan animasi
├── eksperimen/                    skrip percobaan dan verifikasi
│   ├── jalankan_eksperimen.py     seluruh eksperimen (tabel dan grafik)
│   ├── buat_gambar_laporan.py     gambar khusus laporan
│   ├── periksa_reproduksi.py      membandingkan hasil dengan angka acuan
│   ├── verifikasi_networkx.py     memeriksa algoritma pencarian terhadap NetworkX
│   └── acuan/                     tabel acuan untuk pemeriksaan
└── hasil/                         keluaran eksperimen
    ├── tabel/                     tabel CSV
    ├── gambar/                    grafik dan gambar
    └── log_eksperimen.txt
```

## Persyaratan dan instalasi
- Python 3.10 atau lebih baru (dikembangkan dan diuji di Python 3.12)
- Pustaka (lihat `requirements.txt`): **numpy**, **matplotlib**, dan *(opsional, hanya untuk verifikasi)* **networkx**

```bash
git clone https://github.com/<USERNAME>/<NAMA-REPO>.git
cd <NAMA-REPO>

python -m venv .venv                  # opsional, disarankan
.\.venv\Scripts\Activate.ps1          # Windows PowerShell   (Linux/Mac: source .venv/bin/activate)

pip install -r requirements.txt
```

## Cara menjalankan

### Menu interaktif
```bash
python main.py
```

| Menu | Fungsi |
|---|---|
| 1 | Pilih algoritma pencarian: `BFS`, `GREEDY`, atau `ASTAR` |
| 2 | Pilih skenario sensor (`normal` / `darurat_panas`); masukan fuzzy kembali ke nilai skenario |
| 3 | Ubah masukan fuzzy satu rak, format `RAK=SUHU,BEBAN` (contoh: `B=24,15`) |
| 4 | Lihat masukan sensor dan prioritas fuzzy tiap rak |
| 5 | Ubah rintangan: balik sel `#` dan `.`, format `baris,kolom` (contoh: `9,13`) |
| 6 | Jalankan misi dan tampilkan peta (tutup jendela untuk kembali ke menu) |
| 7 | Jalankan misi dengan animasi robot |
| 8 | Bandingkan BFS, Greedy, dan A\* pada satu pasang titik (contoh: `S,E`) |
| 9 | Ubah seed GA |
| 0 | Keluar |

Perubahan lewat menu hanya berlaku selama program berjalan. Untuk perubahan permanen, ubah `config/config.json`.

### Sekali jalan (tanpa menu)
```bash
python main.py --run                                              # pengaturan bawaan (A*, skenario normal)
python main.py --run --algo BFS --scenario darurat_panas          # pilih algoritma dan skenario
python main.py --run --set B=24,15 --set E=26,20                  # ubah masukan fuzzy
python main.py --run --toggle 9,11 --toggle 9,12 --toggle 9,13    # ubah rintangan
python main.py --run --animate                                    # animasi robot
python main.py --run --save hasil_saya.png                        # simpan gambar tanpa membuka jendela
```

| Opsi | Keterangan |
|---|---|
| `--run` | Jalankan sekali tanpa menu |
| `--algo {BFS,GREEDY,ASTAR}` | Algoritma pencarian (bawaan: `ASTAR`) |
| `--scenario NAMA` | Skenario sensor dari `config.json` |
| `--set RAK=SUHU,BEBAN` | Ubah masukan fuzzy satu rak (boleh diulang) |
| `--toggle BARIS,KOLOM` | Balik rintangan pada satu sel (boleh diulang) |
| `--seed N` | Seed GA |
| `--animate` | Tampilkan animasi robot |
| `--save FILE` | Simpan gambar ke berkas |
| `--config FILE` | Pakai berkas konfigurasi lain |

### Membaca hasil
Di terminal ditampilkan urutan kunjungan, tabel prioritas tiap rak, rincian setiap leg perjalanan
(langkah, biaya, simpul diperiksa), serta total langkah, total biaya, dan nilai fitness GA.
Di jendela grafik: **kiri** peta dengan rute berwarna (angka kecil = urutan kunjungan),
**kanan atas** prioritas fuzzy tiap rak, **kanan bawah** kurva konvergensi GA.

## Konfigurasi
Semua pengaturan ada di `config/config.json`, sehingga peta dan parameter bisa diubah tanpa menyentuh kode.

| Bagian | Isi |
|---|---|
| `map.grid` | Peta: `S` awal, `A`-`J` rak tujuan, `.` lorong bersih, `c` berkabel, `h` zona panas, `#` rintangan |
| `map.terrain_cost` | Biaya tiap jenis sel |
| `scenarios` | Pembacaan sensor (suhu, beban CPU) tiap rak untuk tiap skenario |
| `active_scenario` | Skenario yang dipakai secara bawaan |
| `fuzzy` | Rentang, himpunan keanggotaan, dan sembilan aturan fuzzy |
| `ga` | Populasi, generasi, peluang crossover/mutasi, elitism, alpha, beta, seed |

Saat dimuat, program memeriksa konfigurasi: ukuran peta minimal 15 x 15, ada rintangan, minimal tiga tingkat biaya,
minimal 8 tujuan, dan semua tujuan dapat dijangkau dari titik awal.

## Menjalankan eksperimen
Jalankan dari folder utama proyek:

```bash
python eksperimen/jalankan_eksperimen.py     # seluruh eksperimen -> hasil/tabel, hasil/gambar, hasil/log_eksperimen.txt
python eksperimen/buat_gambar_laporan.py     # gambar khusus laporan -> hasil/gambar
python eksperimen/periksa_reproduksi.py      # bandingkan hasil dengan angka acuan di eksperimen/acuan
python eksperimen/verifikasi_networkx.py     # periksa algoritma pencarian terhadap NetworkX
```

`jalankan_eksperimen.py` memakai seed tetap, sehingga angka (selain waktu eksekusi) dapat direproduksi dan diperiksa dengan
`periksa_reproduksi.py`. Nama berkas di `hasil/` mengikuti nomor tabel dan gambar pada laporan
(misalnya `tabel4_pencarian.csv` dan `gambar3_pencarian.png`).

## Pemecahan masalah
- **`ModuleNotFoundError`**: jalankan `pip install -r requirements.txt` dengan Python yang sama dengan yang menjalankan program
  (aktifkan `.venv` bila memakainya).
- **`python` tidak dikenali (Windows)**: coba `py main.py`.
- **Jendela grafik tidak muncul** (misalnya di server tanpa layar): gunakan `--save namafile.png`.
- **PowerShell menolak mengaktifkan venv**: jalankan `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, lalu aktifkan lagi.
- **Waktu eksekusi berbeda dari tabel acuan**: wajar, bergantung pada kecepatan komputer.

## Informasi tugas
| | |
|---|---|
| Nama | Ardsyhptra |
| NIM | 101102400018 |
| Kelas | [isi kelas] |
| Program studi | S1 Teknik Komputer, Telkom University Surabaya |
| Mata kuliah | Praktikum Kecerdasan Buatan (Tugas Besar) |
| Video demo | [isi tautan video] |
| Laporan | [isi tautan laporan] |

Bantuan AI dan sumber kode yang digunakan dinyatakan pada Lampiran A laporan.
