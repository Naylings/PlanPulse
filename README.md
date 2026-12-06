# PlanPulse — Event & Task Monitoring (CLI)

> Sistem monitoring progres SOP/tugas Event Organizer (EO) berbasis **Python CLI, MariaDB, NumPy, pandas, dan GitHub** untuk proyek pembelajaran dasar pemrograman.

Dokumen ini adalah rencana implementasi pembelajaran yang diturunkan dari SKPL *Sistem Monitoring Event/Task — PlanPulse* dan disederhanakan agar sesuai dengan materi yang sudah dipelajari. Implementasi berupa aplikasi terminal; bukan aplikasi web atau sistem produksi.

## 1. Ringkasan proyek

PlanPulse memusatkan pencatatan event, divisi, tugas SOP, PIC, deadline, status, kendala, dan laporan agar Project Manager/ketua EO dapat memantau pekerjaan lintas divisi. Aplikasi berjalan melalui terminal (CLI), menyimpan data utama pada database MariaDB, dan menggunakan file CSV/teks untuk latihan operasi file serta ekspor laporan.

### Sasaran MVP

- Mengelola data event, divisi, tugas SOP, PIC, deadline, prioritas, status, dan kendala (FR-04, FR-05, FR-06, FR-07, FR-09).
- Menambah, menampilkan, mengubah, dan menghapus data melalui menu CLI.
- Menerapkan searching, sorting, dan filter pada data tugas (FR-02).
- Menggunakan NumPy untuk pengolahan array numerik dan perhitungan progres (FR-01).
- Menandai tugas terlambat dan mendekati deadline (FR-08).
- Mengelola data utama melalui MariaDB menggunakan perintah SQL dasar dari Python.
- Membaca/menulis file menggunakan `open()` dan pandas untuk log, ekspor, dan laporan CSV (FR-10).
- Menggunakan Git dan GitHub untuk kolaborasi tim.

### Di luar MVP

Fitur lanjutan seperti login multi-user yang aman (hashing password), audit trail lengkap, notifikasi otomatis, lampiran terkelola, ekspor PDF, portal client/owner/vendor, serta akses sponsor/media partner/venue (seluruh fitur Versi 2 SKPL) tidak menjadi target prototipe pembelajaran ini. Bila waktu tersisa, urutan yang disarankan: simulasi role → audit trail sederhana → ekspor PDF.

## 2. Batasan teknologi dan konsep pembelajaran

Implementasi wajib memprioritaskan konsep yang sudah dipelajari di kelas. Fitur tidak boleh dibuat dengan teknik lanjutan yang belum dibahas hanya agar arsitektur terlihat kompleks.

| Materi yang sudah dipelajari | Penerapan di PlanPulse |
|---|---|
| Tipe data | `str`, `int`, `float`, `bool`, `list`, `tuple`, `dict`, `set`; tanggal diolah dengan `datetime.date` dan disimpan sebagai `DATE` di database |
| Pengulangan | `for` dan `while` untuk menu, validasi input, menampilkan data, dan menghitung ringkasan |
| Function dan procedure | Function mengembalikan nilai (mis. `hitung_progres()`); procedure tanpa nilai balik untuk menampilkan menu, mencetak tabel, dan menyimpan data |
| Array (NumPy) | Array NumPy untuk status tugas, sisa hari deadline, dan jumlah tugas per divisi/status |
| Array sorting | Mengurutkan tugas berdasarkan deadline/prioritas/nama dengan algoritma yang dipelajari (bubble/insertion/selection sort) dan dibandingkan dengan `numpy.sort`/`numpy.argsort` |
| Array searching | Linear search untuk kata kunci, binary search untuk ID pada data terurut; `numpy.where`/`searchsorted` sebagai pembanding |
| Operasi file (`open` dan pandas) | `open()` untuk log teks dan salinan file; pandas untuk `read_sql_query`, filter, `groupby`, dan `to_csv` |
| Database (MariaDB dan SQL dasar) | Menyimpan data utama; Python mengakses database melalui konektor MariaDB |
| Git dan GitHub | Clone, branch, commit, push, Pull Request, dan review perubahan tim |
| Module | Memisahkan program menjadi beberapa file `.py` dan mengimpor function dari module lain |

### Batasan implementasi

- **Bahasa:** Python 3.11+ (atau versi yang ditetapkan dosen/tim).
- **Antarmuka:** CLI / terminal menggunakan `input()` dan `print()`.
- **Penyimpanan utama:** MariaDB dengan SQL dasar (`CREATE`, `INSERT`, `SELECT`, `UPDATE`, `DELETE`, `JOIN`).
- **Konektor database:** package Python `mariadb` (MariaDB Connector/Python).
- **Operasi file:** `open()` dan pandas.
- **Array:** NumPy hanya pada bagian yang memang membutuhkan pengolahan array numerik.
- **Module:** beberapa file Python sederhana berdasarkan fungsi program.
- **Pengujian:** pengujian manual dengan skenario input/output; `unittest` boleh dipakai bila sudah diajarkan/disetujui.
- **Version control:** Git dan GitHub, termasuk branch dan Pull Request.
- **Library tambahan yang boleh:** `tabulate` (merapikan tabel terminal) dan `python-dotenv` (membaca `.env`). Keduanya opsional dan harus disetujui tim.

### Batasan implementasi lanjutan

Hindari ORM dan teknik yang belum dipelajari. Class/OOP, inheritance, decorator, asynchronous programming, API/REST, framework web, autentikasi berbasis hashing, server, dan deployment tidak diwajibkan untuk MVP.

CSV bukan penyimpanan utama. CSV dipakai untuk latihan operasi file, pertukaran data, dan ekspor laporan. Data operasional aplikasi disimpan di MariaDB.

### Catatan adaptasi dari SKPL

SKPL awal mendeskripsikan sistem web dan kebutuhan multi-device. Versi pembelajaran ini mempertahankan alur bisnis inti PlanPulse, tetapi mengimplementasikannya melalui menu terminal. Hal berikut **tidak dipenuhi** oleh prototipe CLI dan harus dicatat sebagai batasan, bukan diklaim selesai:

| Kebutuhan SKPL | Status di versi CLI |
|---|---|
| NFR-PO-01 akses multi-device (browser/tablet/smartphone) | Diganti: berjalan di OS apa pun yang memiliki Python |
| NFR-PE-01 beban 500 pengguna bersamaan | Diganti: uji kecepatan query dashboard ≤ 2 detik pada data seed besar (mis. 5.000 tugas) |
| NFR-SE-01 autentikasi dan perlindungan data | Hanya simulasi role pada menu |
| Bab 9 arsitektur web 3-tier | Diganti procedural-modular; pemisahan tanggung jawab tetap per module |

## 3. Struktur program sederhana

Gunakan pendekatan **procedural dan modular**: program utama mengatur alur, sedangkan module lain berisi kumpulan function/procedure. Hindari membuat lapisan arsitektur yang terlalu banyak.

```text
planpulse/
├── README.md
├── requirements.txt          # numpy, pandas, mariadb
├── .env.example              # contoh konfigurasi tanpa password asli
├── .gitignore
├── database/
│   ├── schema.sql            # pembuatan database dan tabel
│   └── seed.sql              # data dummy
├── data/
│   └── samples/              # CSV contoh dan hasil ekspor
├── logs/
│   └── app.log               # log teks (ditulis dengan open "a")
├── src/
│   └── planpulse/
│       ├── __init__.py
│       ├── __main__.py        # titik mulai program
│       ├── config.py          # konstanta: STATUS, PRIORITAS, BATAS_HARI
│       ├── database.py        # koneksi MariaDB
│       ├── menu.py            # menu utama dan navigasi
│       ├── event.py           # function/procedure data event
│       ├── division.py        # function/procedure data divisi
│       ├── task.py            # function/procedure data tugas
│       ├── issue.py           # function/procedure data kendala
│       ├── search_sort.py     # searching dan sorting
│       ├── monitor.py         # progres, deadline, tugas kritis (NumPy)
│       ├── report.py          # ringkasan dan laporan (pandas)
│       ├── validators.py      # validasi input
│       └── file_handler.py    # membaca/menulis teks & CSV
├── tests/                    # skenario uji / unittest (opsional)
└── docs/                     # catatan desain, skenario demo
```

Nama dan jumlah file boleh disederhanakan sesuai pembagian kerja. Satu module sebaiknya punya tanggung jawab yang jelas.

### Pola alur program

```text
Mulai
  |
Pilih role simulasi (opsional)
  |
Tampilkan menu (while)
  |
Baca pilihan (input)
  |
Periksa pilihan (if/elif/else)
  |
Panggil function/procedure pada module terkait
  |
Baca/tulis data utama melalui MariaDB; gunakan CSV/teks untuk file latihan dan ekspor
  |
Tampilkan umpan balik [OK] Berhasil / [X] Gagal: alasan
  |
Kembali ke menu sampai pengguna memilih Keluar
```

### Aturan penulisan untuk tim

1. Gunakan tipe data sederhana dan jelaskan tipe setiap data penting.
2. Gunakan `if/elif/else`, `for`, dan `while` untuk alur program.
3. Pecah proses berulang menjadi function/procedure dengan nama yang jelas.
4. Satu function mengerjakan satu tugas utama; hindari function yang terlalu panjang.
5. Gunakan array NumPy sesuai kebutuhan materi. Jangan memaksakan NumPy untuk data teks jika list atau pandas lebih mudah.
6. Searching dan sorting harus menjadi bagian yang terlihat dan dapat didemonstrasikan.
7. Pisahkan seluruh SQL ke module `database.py`/module data terkait, dan seluruh baca/tulis file ke `file_handler.py`.
8. Validasi input sebelum data ditulis ke database atau file.
9. Backup database sebelum uji coba yang berisiko mengubah banyak record.
10. Gunakan nama variabel dan komentar yang mudah dipahami anggota kelompok.

## 4. Simulasi role pengguna (opsional)

Jika kelompok ingin mempertahankan peran dari SKPL, gunakan role sebagai **simulasi alur menu**, bukan sistem autentikasi/keamanan sungguhan. Pengguna memilih role saat program dimulai.

Role yang dapat disimulasikan:

- `PROJECT_MANAGER`: melihat ringkasan seluruh event dan mengelola data utama.
- `DIVISION_COORDINATOR`: membuat tugas divisi, memperbarui status, dan menindaklanjuti kendala.
- `PIC`: melihat tugas miliknya, memperbarui status, dan melapor kendala.
- `DOCUMENTATION`: melihat progres dan laporan (baca saja).
- `IT_ADMIN`: mengelola data contoh atau pengguna simulasi bila diperlukan.

Pembatasan menu disimpan pada `dict` di `config.py` dan dicek dengan `if/elif`:

| Fitur | PM | Koordinator | PIC | Dokumentasi | IT |
|---|:-:|:-:|:-:|:-:|:-:|
| Dashboard & filter | ✔ | ✔ | – | – | – |
| Kelola event/divisi | ✔ | ✔ | – | – | – |
| Buat tugas & set PIC | ✔ | ✔ | – | – | – |
| Lihat tugas sendiri | ✔ | ✔ | ✔ | – | – |
| Update status | ✔ | ✔ | ✔ | – | – |
| Lapor/eskalasi kendala | ✔ | ✔ | ✔ | – | – |
| Laporan & bukti (baca saja) | ✔ | – | – | ✔ | – |
| Kelola pengguna simulasi | – | – | – | – | ✔ |

Jangan menyebut simulasi ini sebagai autentikasi aman atau kontrol akses produksi. Jika waktu terbatas, kerjakan role setelah fitur data, searching, sorting, dan laporan selesai.

## 5. Model data dan database MariaDB

MariaDB menjadi penyimpanan utama aplikasi. Gunakan tabel dengan relasi sederhana dan SQL dasar. File CSV tetap digunakan untuk latihan `open()`, pandas, pertukaran data, serta ekspor laporan.

| Tabel | Kolom inti | Relasi/Tujuan |
|---|---|---|
| `events` | `event_id`, `event_name`, `start_date`, `end_date`, `status` | Data event; `event_id` sebagai primary key |
| `divisions` | `division_id`, `event_id`, `division_name`, `coordinator` | Data divisi; `event_id` foreign key ke `events` |
| `tasks` | `task_id`, `event_id`, `division_id`, `task_name`, `description`, `pic`, `deadline`, `priority`, `status` | Data tugas SOP; terhubung ke event dan divisi |
| `issues` | `issue_id`, `task_id`, `reported_by`, `description`, `urgency`, `issue_status` | Data kendala; `task_id` foreign key ke `tasks` |

### Aturan pengolahan data

- Gunakan ID sederhana dan konsisten, misalnya `E001`, `D001`, `T001`, `I001`.
- Gunakan tipe SQL yang sesuai: `VARCHAR` untuk teks/ID, `DATE` untuk tanggal, `TEXT` untuk deskripsi panjang.
- Nilai baku: status tugas `Belum Dimulai`, `Sedang Dikerjakan`, `Selesai`, `Tertunda` (sesuai FR-07); prioritas `Rendah`, `Sedang`, `Tinggi`, `Kritis`; urgensi kendala `Rendah`, `Sedang`, `Tinggi`; status kendala `Dilaporkan`, `Ditindaklanjuti`, `Dieskalasi`, `Selesai`.
- Simpan konstanta tersebut sebagai `tuple` di `config.py` dan validasi input terhadapnya.
- Gunakan primary key untuk identitas record dan foreign key untuk hubungan antar tabel.
- Terapkan `INSERT`, `SELECT`, `UPDATE`, `DELETE` melalui function/procedure pada module terkait.
- Gunakan parameterized query untuk input pengguna; jangan menggabungkan teks input langsung ke string SQL.
- Tutup cursor dan koneksi setelah selesai, serta tampilkan pesan jelas jika koneksi gagal.
- NumPy digunakan untuk operasi array numerik, bukan pengganti database.
- Pandas dipakai mengolah hasil query menjadi tabel dan mengekspor laporan CSV.
- `open()` dipakai untuk log aktivitas dan latihan file dasar.

### Contoh penerapan array, searching, sorting, dan file

- **Array NumPy:** `status = np.array([...])`, lalu `np.mean(status == "Selesai") * 100` untuk persentase progres; `np.unique(..., return_counts=True)` untuk jumlah per status.
- **Tugas kritis:** hitung sisa hari ke deadline sebagai array, lalu `np.where((sisa < 0) & belum_selesai)` untuk terlambat dan `np.where((sisa >= 0) & (sisa <= 3) & belum_selesai)` untuk mendekati deadline.
- **Sorting:** urutkan daftar tugas berdasarkan deadline terdekat atau prioritas tertinggi.
- **Searching:** cari tugas berdasarkan `task_id`, nama (cocok sebagian, tidak peka huruf besar/kecil), PIC, atau status.
- **Pandas:** `read_sql_query` → filter baris → `groupby("division")` → `to_csv`.
- **Open:** setiap perubahan status ditulis sebagai satu baris ke `logs/app.log` dengan mode `"a"` (riwayat sederhana pengganti audit trail).

Pilih algoritma sorting/searching sesuai yang diajarkan di kelas. Jika menggunakan fungsi bawaan NumPy/pandas, jelaskan fungsi tersebut dan pastikan dosen mengizinkannya untuk penilaian algoritma.

## 6. Alur penggunaan CLI

Contoh menu setelah pengguna memilih role (simulasi):

```text
PlanPulse — Event & Task Monitoring
Role simulasi: PROJECT_MANAGER

1. Dashboard
2. Kelola Event & Divisi
3. Kelola Tugas SOP
4. Cari / Filter / Urutkan Tugas
5. Tugas Kritis & Terlambat
6. Kendala & Eskalasi
7. Laporan (CSV)
0. Keluar
Pilih menu:
```

Contoh alur PIC:

```text
Tugas Saya
1. Lihat daftar tugas
2. Detail tugas
3. Update status
4. Laporkan kendala
0. Kembali
```

Contoh tampilan dashboard:

```text
=== DASHBOARD ===
Progres keseluruhan : 42.5 %
Total tugas         : 40 | Selesai: 17 | Berjalan: 12 | Belum: 8 | Tertunda: 3
Progres per divisi  : Acara 60.0 % | Humas 35.0 % | Logistik 30.0 %
Tugas terlambat     : 4  | Mendekati deadline (<= 3 hari): 5
```

Perintah CLI wajib memberi konfirmasi untuk aksi destruktif (hapus), validasi input, dan pesan berhasil/gagal yang jelas (NFR-O-01). Jangan mengandalkan menu sebagai kontrol keamanan.

## 7. Backlog implementasi — disesuaikan dengan materi

Urutan task berikut sengaja disederhanakan. Fokus penilaian adalah penerapan materi dasar pemrograman, bukan banyaknya teknologi yang digunakan.

### EPIC 0 — Persiapan program

- [ ] **PP-001 — Inisialisasi repository dan struktur module**
  - Buat struktur folder `src/planpulse`, `database`, `data`, `logs`, dan `docs`.
  - Buat file awal `__main__.py`, `menu.py`, `config.py`, dan `__init__.py`.
  - Acceptance: program dapat dijalankan dan menampilkan menu awal.
- [ ] **PP-002 — Setup Python dan library**
  - Buat `requirements.txt` berisi NumPy, pandas, dan mariadb.
  - Dokumentasikan cara membuat virtual environment dan memasang library.
  - Acceptance: import NumPy, pandas, dan mariadb berhasil pada environment proyek.
- [ ] **PP-003 — Git hygiene dan data contoh**
  - Tambahkan `.gitignore` untuk `.venv`, `__pycache__`, `.env`, `logs/`, dan hasil ekspor.
  - Siapkan `.env.example`, `seed.sql`, dan CSV contoh dengan header konsisten.
  - Acceptance: data contoh dapat dibaca dan file lokal tidak ikut commit.
- [ ] **PP-004 — Menu utama dan validasi pilihan**
  - Buat menu dengan `while`, `if/elif/else`, `input()`, dan `print()`.
  - Buat procedure `tampilkan_menu()` dan function `validasi_pilihan()`.
  - Acceptance: pilihan tidak valid ditangani dan menu berulang sampai pengguna memilih keluar.

### EPIC 1 — Tipe data, function, operasi file, dan database

- [ ] **PP-010 — Definisi data event, divisi, dan konstanta**
  - Tentukan kolom, tipe data, serta `tuple` konstanta status/prioritas/urgensi di `config.py`.
  - Acceptance: contoh data direpresentasikan dengan tipe data yang konsisten.
- [ ] **PP-011 — Operasi file dasar dengan `open()` dan pandas**
  - Buat function membaca/menulis teks (`logs/app.log`) dan CSV.
  - Gunakan pandas untuk membaca, memfilter, dan mengekspor CSV.
  - Acceptance: log tertulis, CSV contoh terbaca, dan file hasil ekspor berhasil dibuat.
- [ ] **PP-012 — Setup database MariaDB**
  - Buat database `planpulse_db` dan keempat tabel sesuai model data.
  - Acceptance: anggota tim dapat terhubung ke database lokal dan melihat tabel.
- [ ] **PP-013 — Koneksi Python ke MariaDB**
  - Buat module `database.py` untuk membuka dan menutup koneksi.
  - Simpan konfigurasi di environment variable/`.env` yang tidak di-commit.
  - Acceptance: program menguji koneksi dan menampilkan pesan jika koneksi gagal.
- [ ] **PP-014 — CRUD data melalui SQL dasar**
  - Buat function/procedure `INSERT`, `SELECT`, `UPDATE`, `DELETE` untuk event/divisi/tugas/kendala.
  - Gunakan parameterized query.
  - Acceptance: perubahan tersimpan di MariaDB dan dapat dibaca kembali setelah program ditutup.
- [ ] **PP-015 — Validasi input**
  - Buat module `validators.py`: tidak kosong, format tanggal `YYYY-MM-DD`, ID ada, nilai termasuk daftar baku.
  - Acceptance: input salah ditolak dengan pesan jelas dan pengguna diminta mengulang (loop).

### EPIC 2 — Pengulangan, searching, dan sorting

- [ ] **PP-020 — Daftar tugas dan detail tugas** (FR-06)
  - Tampilkan tugas dengan pengulangan dan format tabel terminal yang rapi.
  - Acceptance: semua tugas dapat dilihat dan detail dapat dipilih berdasarkan ID.
- [ ] **PP-021 — Searching tugas** (FR-02)
  - Linear search kata kunci pada nama/PIC/status; binary search untuk ID pada data terurut.
  - Acceptance: hasil yang cocok ditampilkan; pesan sesuai muncul jika tidak ditemukan.
- [ ] **PP-022 — Sorting tugas**
  - Implementasi manual (bubble/insertion sort) berdasarkan deadline, prioritas, atau nama; bandingkan dengan `np.argsort`.
  - Acceptance: urutan benar dan data sumber tidak berubah tanpa tindakan simpan.
- [ ] **PP-023 — Filter tugas** (FR-02)
  - Filter berdasarkan event, divisi, PIC, status, dan rentang deadline.
  - Acceptance: hasil hanya menampilkan data yang memenuhi kriteria.

### EPIC 3 — Proses monitoring event

- [ ] **PP-030 — Pengelolaan event dan divisi** (FR-04)
  - Sediakan tambah, tampil, ubah, dan hapus data event/divisi.
  - Acceptance: hubungan event–divisi menggunakan ID yang valid; hapus event yang masih punya divisi ditolak/dikonfirmasi.
- [ ] **PP-031 — Pengelolaan tugas SOP dan PIC** (FR-05)
  - Sediakan tambah, tampil, ubah, dan hapus tugas; tetapkan PIC, deadline, dan prioritas.
  - Acceptance: setiap tugas memiliki ID unik dan data wajib tervalidasi.
- [ ] **PP-032 — Pembaruan status dan kendala** (FR-07, FR-09)
  - PIC/Koordinator mengubah status tugas, mencatat kendala beserta urgensi, dan menandai eskalasi.
  - Setiap perubahan status ditulis ke `logs/app.log` (waktu, pengguna simulasi, perubahan).
  - Acceptance: status dan kendala tersimpan di MariaDB; log bertambah satu baris per perubahan.
- [ ] **PP-033 — Pemeriksaan deadline** (FR-08)
  - Bandingkan deadline dengan tanggal acuan (tanggal sistem atau input pengguna).
  - Acceptance: tugas selesai, terlambat, dan mendekati deadline dibedakan dengan benar.

### EPIC 4 — Array NumPy, dashboard, dan laporan

- [ ] **PP-040 — Pengolahan array NumPy**
  - Buat array status, sisa hari, dan jumlah tugas per status/divisi.
  - Acceptance: hasil perhitungan cocok dengan dataset contoh.
- [ ] **PP-041 — Dashboard progres** (FR-01)
  - Hitung total tugas, selesai, berjalan, persentase progres keseluruhan dan per divisi.
  - Acceptance: hasil benar untuk data kosong (tanpa pembagian dengan nol) maupun data berisi.
- [ ] **PP-042 — Laporan CSV dengan pandas** (FR-10, FR-11)
  - Ambil data dari MariaDB, bentuk tabel, simpan laporan progres/kendala/tugas selesai ke CSV; Dokumentasi hanya dapat membaca.
  - Acceptance: file laporan memiliki header dan isi yang benar dan tidak menimpa file sumber.
- [ ] **PP-043 — Uji data dan perbaikan**
  - Uji data kosong, input tidak valid, ID tidak ditemukan, koneksi gagal, dan file tidak tersedia.
  - Acceptance: program tidak berhenti mendadak untuk skenario yang sudah ditentukan.
- [ ] **PP-044 — Uji kecepatan dashboard** (NFR-PE-01, versi CLI)
  - Isi 5.000 tugas dummy, ukur dengan `time.perf_counter()`.
  - Acceptance: dashboard tampil ≤ 2 detik.

### EPIC 5 — Integrasi dan dokumentasi

- [ ] **PP-050 — Integrasi seluruh module**
  - Hubungkan menu (termasuk simulasi role) ke function/procedure tiap module.
  - Acceptance: alur utama berjalan dari menu sampai penyimpanan.
- [ ] **PP-051 — Uji penerimaan dan demonstrasi**
  - Skenario demo: tambah event → tambah tugas → cari → urutkan → update status → lapor kendala → dashboard → ekspor.
  - Acceptance: semua skenario demo berhasil dijalankan.
- [ ] **PP-052 — Dokumentasi dan rilis tugas**
  - Lengkapi petunjuk instalasi, schema, format CSV, pembagian module, dan keterbatasan program.
  - Acceptance: anggota lain dapat menjalankan proyek mengikuti README.

## 8. Urutan pengerjaan yang disarankan

Mengikuti jadwal empat minggu pada Bab 7 SKPL:

| Periode | Fokus | Task utama | Deliverable |
|---|---|---|---|
| Minggu 1 | Fondasi Python, file, dan database | PP-001–004, PP-010–015 | Struktur module, menu, konstanta, operasi file, koneksi MariaDB, CRUD dasar |
| Minggu 2 (Sprint 1) | Data utama dan pengolahan | PP-020–023, PP-030–031 | Event, divisi, tugas, PIC, searching, sorting, filter |
| Minggu 3 (Sprint 2) | Monitoring | PP-032–033, PP-040–041 | Status, kendala, deadline, array NumPy, dashboard |
| Minggu 4 (Sprint 3) | Laporan dan integrasi | PP-042–044, PP-050–052 | Laporan CSV, pengujian, program terpadu, dokumentasi |

### Saran pembagian anggota

| Anggota | Fokus |
|---|---|
| Naya | Setup repo, database, koneksi, simulasi role, `validators` |
| Fadli | Event, divisi, tugas, PIC, menu koordinator |
| Raihan | Status, kendala, deadline, log file, menu PIC |
| Azka | NumPy dashboard, sorting/searching, laporan pandas, pengujian |

Semua anggota tetap menulis sebagian function dasar (loop, function, file) agar materi terpenuhi merata. Pastikan operasi baca/tulis file dan fungsi dasar berjalan sebelum mengerjakan dashboard.

## 9. Strategi Git, branch, dan commit

### Branch

- `main`: selalu stabil; hanya menerima perubahan yang sudah direview.
- `develop`: integrasi pekerjaan sprint (opsional jika alur tim memerlukan).
- `feature/PP-xxx-short-name`: satu task/fitur.
- `fix/PP-xxx-short-name`: perbaikan bug.
- `docs/PP-xxx-short-name`: perubahan dokumentasi.

### Format commit

Gunakan Conventional Commits:

```text
<type>(<scope>): <imperative summary>

Refs: PP-xxx
```

Type yang digunakan: `chore`, `docs`, `feat`, `fix`, `test`, `refactor`, `perf`, `build`.

### Urutan commit yang disarankan

| Urutan | Commit message | Isi |
|---|---|---|
| 1 | `chore: initialize PlanPulse CLI repository` | Struktur awal, ignore, entry point |
| 2 | `docs: add implementation roadmap and constraints` | README dan backlog |
| 3 | `build: add numpy pandas and mariadb requirements` | Daftar library |
| 4 | `feat(menu): add repeating main menu` | Menu dengan while dan validasi |
| 5 | `feat(files): read and write log and csv files` | Operasi file open/pandas |
| 6 | `feat(database): connect to MariaDB` | Koneksi database |
| 7 | `feat(database): implement basic CRUD queries` | CRUD SQL dasar |
| 8 | `feat(search): search tasks by id and keyword` | Searching |
| 9 | `feat(sort): sort tasks by deadline and priority` | Sorting |
| 10 | `feat(events): manage events and divisions` | Event/divisi |
| 11 | `feat(tasks): manage SOP tasks and PIC` | Tugas/PIC |
| 12 | `feat(tracking): update status and record issues` | Status/kendala |
| 13 | `feat(monitor): detect late tasks with numpy` | Deadline dan tugas kritis |
| 14 | `feat(dashboard): calculate progress with numpy` | Dashboard |
| 15 | `feat(reports): export summaries with pandas` | Laporan CSV |
| 16 | `test: verify program with sample datasets` | Pengujian skenario |
| 17 | `fix: resolve issues found during testing` | Perbaikan bug |
| 18 | `docs: complete setup and contributor guide` | Panduan akhir |
| 19 | `chore: prepare PlanPulse v1.0 submission` | Finalisasi, tag `v1.0` |

### Tag rilis

`v0.1` (akhir Sprint 1), `v0.2` (akhir Sprint 2), `v1.0` (MVP final).

### Checklist setiap PR

- [ ] Terhubung dengan issue `PP-xxx`.
- [ ] Scope kecil dan satu tujuan.
- [ ] Tidak ada credential atau data pribadi.
- [ ] Searching/sorting dan operasi file diuji dengan data contoh.
- [ ] Function/procedure dan module yang ditambahkan terdokumentasi.
- [ ] Query database diuji dan data contoh dapat dibaca kembali.
- [ ] File CSV ekspor memiliki header dan format kolom yang konsisten.
- [ ] Skenario uji manual relevan berhasil.
- [ ] README/dokumentasi diperbarui bila perilaku berubah.

## 10. Definition of Done

Sebuah task dianggap selesai bila:

1. Acceptance criteria task terpenuhi.
2. Implementasi menggunakan konsep yang sudah dipelajari: tipe data, percabangan, pengulangan, function/procedure, array NumPy, sorting, searching, operasi file, database, dan module sesuai kebutuhan task.
3. Input divalidasi sebelum diproses atau disimpan.
4. Program menampilkan pesan yang mudah dipahami untuk input salah, data tidak ditemukan, atau koneksi/file bermasalah.
5. Data di MariaDB tetap tersedia setelah program ditutup dan dibuka kembali; file CSV ekspor dapat dibaca kembali.
6. Skenario uji yang relevan telah dicoba.
7. Tidak ada file sementara, environment lokal, atau data pribadi yang ikut ter-commit.
8. Perubahan telah direview dan digabungkan ke branch tujuan.

## 11. Rencana pengujian dan kriteria penerimaan

| Materi/fitur | Skenario minimum | Hasil yang diharapkan |
|---|---|---|
| Tipe data | Input ID, nama, jumlah, tanggal, status | Data divalidasi dan disimpan dalam format konsisten |
| Pengulangan | Menu diulang; tampilkan banyak record | Program kembali ke menu sampai pilih keluar; semua record tampil |
| Function/procedure | Panggil fungsi validasi, pencarian, simpan | Setiap fungsi menghasilkan keluaran/aksi sesuai tugasnya |
| File | File tersedia, kosong, atau belum ada | File dibaca/disimpan dengan benar; kondisi khusus diberi pesan |
| Database | Koneksi berhasil/gagal; data ada/kosong; CRUD | Koneksi ditangani dengan pesan jelas; SQL menghasilkan data benar |
| Searching | ID/kata kunci ditemukan dan tidak ditemukan | Record tepat ditampilkan atau pesan tidak ditemukan |
| Sorting | Data acak diurutkan | Urutan sesuai kunci yang dipilih; hasil sama dengan `np.argsort` |
| NumPy | Hitung jumlah/progres dari array | Nilai cocok dengan hitungan manual |
| Pandas | Baca data, filter, ekspor | Kolom dan isi laporan sesuai data sumber |
| Monitoring | Update status dan catat kendala | Perubahan tersimpan di MariaDB; log bertambah |
| Deadline | Tugas lewat, hari ini, 3 hari lagi, selesai | Diklasifikasikan benar; tugas selesai tidak ditandai terlambat |
| Dashboard | Dataset kosong dan berisi | Tidak ada pembagian dengan nol; persentase benar |
| Role simulasi | PIC membuka menu laporan | Menu ditolak dengan pesan jelas |
| Kecepatan | 5.000 tugas dummy | Dashboard ≤ 2 detik |

**Catatan:** pengujian ini adalah pengujian prototipe pembelajaran. Belum mencakup pengujian keamanan, beban multi-user, transaksi database, atau ketersediaan layanan produksi.

## 12. Setup developer

### Persiapan aplikasi

Pastikan Python dan MariaDB Server sudah terpasang. Buat virtual environment lalu pasang dependency:

```bash
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1

# Linux/macOS
source .venv/bin/activate

python -m pip install --upgrade pip
python -m pip install numpy pandas mariadb
```

Jika repository memiliki `requirements.txt`, gunakan `python -m pip install -r requirements.txt`.

### Setup database MariaDB

1. Jalankan layanan MariaDB di komputer masing-masing atau gunakan server database tim.
2. Buka MariaDB melalui terminal atau client GUI yang digunakan di kelas.
3. Jalankan `database/schema.sql`. Contoh awal:

```sql
CREATE DATABASE planpulse_db;
USE planpulse_db;

CREATE TABLE events (
    event_id VARCHAR(10) PRIMARY KEY,
    event_name VARCHAR(100) NOT NULL,
    start_date DATE,
    end_date DATE,
    status VARCHAR(30) NOT NULL
);

CREATE TABLE divisions (
    division_id VARCHAR(10) PRIMARY KEY,
    event_id VARCHAR(10) NOT NULL,
    division_name VARCHAR(100) NOT NULL,
    coordinator VARCHAR(100),
    FOREIGN KEY (event_id) REFERENCES events(event_id)
);

CREATE TABLE tasks (
    task_id VARCHAR(10) PRIMARY KEY,
    event_id VARCHAR(10) NOT NULL,
    division_id VARCHAR(10),
    task_name VARCHAR(150) NOT NULL,
    description TEXT,
    pic VARCHAR(100),
    deadline DATE,
    priority VARCHAR(20),
    status VARCHAR(30) NOT NULL,
    FOREIGN KEY (event_id) REFERENCES events(event_id),
    FOREIGN KEY (division_id) REFERENCES divisions(division_id)
);

CREATE TABLE issues (
    issue_id VARCHAR(10) PRIMARY KEY,
    task_id VARCHAR(10) NOT NULL,
    reported_by VARCHAR(100),
    description TEXT NOT NULL,
    urgency VARCHAR(20),
    issue_status VARCHAR(30),
    FOREIGN KEY (task_id) REFERENCES tasks(task_id)
);
```

4. Buat user database khusus aplikasi dengan hak akses hanya pada `planpulse_db`. Jangan gunakan akun `root` untuk aplikasi sehari-hari.
5. Catat host, port, username, dan cara menjalankan SQL setup di dokumentasi tim. Jangan mencatat password asli di README.

### Konfigurasi koneksi

Sediakan `.env.example` tanpa password asli. Setiap anggota membuat `.env` lokal sendiri dan tidak meng-commit file tersebut:

```text
DB_HOST=localhost
DB_PORT=3306
DB_USER=planpulse_user
DB_PASSWORD=isi_password_lokal
DB_NAME=planpulse_db
```

Module `database.py` membaca konfigurasi tersebut dan memakai package `mariadb` untuk membuat koneksi. Tangani kesalahan koneksi dan selalu tutup koneksi setelah operasi selesai.

### Setup operasi file

- Folder `data/` untuk CSV contoh dan hasil ekspor laporan.
- Folder `logs/` untuk `app.log` (mode append dengan `open()`).
- Gunakan pandas untuk membaca hasil query dan mengekspor laporan CSV.
- MariaDB adalah sumber data utama; CSV hanya file latihan/pertukaran/ekspor.

### Contoh `requirements.txt`

```text
numpy
pandas
mariadb
```

Jalankan aplikasi dengan `python -m planpulse` (dari folder `src/`) atau perintah yang ditetapkan tim.

## 13. Konfigurasi dan pengelolaan database/file

Pengaturan yang perlu disepakati:

- Host, port, nama user, dan nama database (tanpa menyimpan password di repository).
- File `database/schema.sql` dan `seed.sql` serta urutan menjalankannya.
- Nama tabel, kolom, tipe data, primary key, dan foreign key.
- Module yang bertanggung jawab atas koneksi dan query.
- Format tanggal (`YYYY-MM-DD`) dan nilai status/prioritas/urgensi.
- Folder CSV contoh dan hasil ekspor; format nama file laporan.
- Siapa yang boleh mengubah schema database.

Setiap perubahan struktur tabel harus dikoordinasikan dan disertai pembaruan file SQL/dokumentasi agar semua anggota memakai schema yang sama.

## 14. Backup dan operasional data

- Gunakan database lokal masing-masing atau database pengembangan tim dengan data dummy.
- Ekspor/backup database sebelum uji edit/hapus massal atau perubahan schema.
- Jangan commit password, token, dump database berisi data pribadi, atau file operasional rahasia.
- Pastikan file laporan CSV tidak menimpa file sumber.
- Gunakan file SQL untuk membuat ulang schema dan data contoh.
- Untuk database bersama, koordinasikan perubahan dan jangan menghapus data anggota lain.

## 15. Keputusan yang perlu dikunci tim sebelum implementasi

- [ ] Versi Python yang digunakan semua anggota.
- [ ] Apakah NumPy dan pandas keduanya wajib, atau pandas hanya untuk file/laporan.
- [ ] Algoritma sorting/searching yang harus dibuat sendiri sesuai materi dosen, dibanding fungsi bawaan.
- [ ] Format tanggal dan daftar status/prioritas/urgensi yang baku.
- [ ] Nama database, tabel, kolom, tipe data, primary key, dan foreign key MariaDB.
- [ ] Cara pembagian akses database untuk anggota tim.
- [ ] Format CSV untuk data contoh dan ekspor laporan.
- [ ] Apakah role hanya simulasi pilihan menu atau perlu aturan akses sederhana.
- [ ] Batas "mendekati deadline" (usulan: 3 hari).
- [ ] Kriteria dan tingkat eskalasi kendala (SKPL FR-09 menyatakan disepakati tim).
- [ ] Apakah FR-13 (persetujuan perubahan penting) tetap V2; elicitation menandainya "Wajib (MVP)" sedangkan SKPL menaruhnya di V2.
- [ ] Repository GitHub, branch default, branch target PR, aturan review, dan maintainer.
- [ ] Pembagian module dan file antaranggota agar tidak terjadi konflik saat merge.

## 16. Traceability SKPL → implementasi pembelajaran

| Kebutuhan SKPL | Implementasi versi pembelajaran |
|---|---|
| FR-01 Dashboard ringkasan progres | PP-040–041: ambil data dari MariaDB, hitung ringkasan dengan array NumPy |
| FR-02 Filter & pencarian tugas | PP-021 dan PP-023: searching/filter berdasarkan ID, nama, PIC, status, deadline |
| FR-03 Audit trail | Disederhanakan: log perubahan ke `logs/app.log` (PP-032); tabel audit lengkap ditunda |
| FR-04 Kelola event & divisi | PP-030: tambah/ubah/hapus melalui module dan MariaDB |
| FR-05 Manajemen tugas & PIC | PP-031: data tugas dan PIC dalam MariaDB; checklist dan lampiran ditunda |
| FR-06 Melihat/menerima tugas | PP-020: daftar dan detail tugas |
| FR-07 Pembaruan status | PP-032: ubah status dan simpan ke MariaDB |
| FR-08 Deadline/pengingat/tugas kritis | PP-033: periksa deadline dengan NumPy; "notifikasi" berupa daftar yang tampil saat menu dibuka |
| FR-09 Pelaporan kendala & eskalasi | PP-032: catat kendala dan status eskalasi sederhana |
| FR-10 Laporan progres/kendala/tugas selesai | PP-042: query MariaDB, olah dengan pandas, ekspor CSV (PDF ditunda) |
| FR-11 Akses bukti & riwayat | PP-042: role Dokumentasi baca saja; bukti dapat berupa nama/lokasi file sederhana |
| FR-12 Login, akun, role, hak akses | Simulasi role sederhana (bagian 4); autentikasi aman bukan target |
| FR-13 s.d. FR-23 (Versi 2) | Tidak dikerjakan |

Tidak semua FR SKPL dapat diwujudkan secara penuh dengan materi saat ini. Prioritaskan fitur yang sekaligus memenuhi kebutuhan monitoring dan menunjukkan konsep yang sudah diajarkan.

## 17. Referensi sumber

Rencana ini disusun berdasarkan dokumen **SKPL Sistem Monitoring Event Task — PlanPulse**, khususnya:

- Bab 1–3: tujuan, ruang lingkup, aktor, FR-01–FR-12, dan NFR MVP.
- Bab 4–5: flowmap, DFD, dan kamus data.
- Bab 6–8: Agile Scrum, tiga sprint, jadwal empat minggu, dan asumsi anggaran.
- Bab 9: rancangan arsitektur dan basis data.

Versi README ini menyederhanakan rancangan SKPL menjadi aplikasi CLI procedural dan modular dengan MariaDB sebagai penyimpanan utama, serta `open()`/pandas untuk operasi file. GitHub digunakan untuk kolaborasi. Arsitektur web dan REST API di luar batas implementasi CLI; ini adalah keputusan implementasi pembelajaran, bukan perubahan terhadap isi SKPL asli.

## 18. Panduan kolaborasi untuk anggota tim

Bagian ini adalah panduan kerja Git untuk anggota yang baru bergabung. Panduan ini **tidak menambah atau mengubah task fitur PlanPulse**; tujuannya menyamakan cara setiap anggota mengambil kode, mengerjakan task, dan mengirim perubahan.

### 18.1. Persiapan sebelum clone

Pastikan perangkat memiliki Git, Python sesuai versi tim, editor kode (mis. VS Code), MariaDB, dan akses ke repository **GitHub** tim (izin clone, push branch, dan membuat Pull Request).

```bash
git --version
python --version
```

Jika `python` tidak dikenali di Windows, coba `py --version`. Atur identitas Git satu kali:

```bash
git config --global user.name "Nama Anggota"
git config --global user.email "email-akun-git@example.com"
```

Autentikasi memakai SSH key atau HTTPS/token GitHub. Jangan menaruh token/password di URL remote, source code, atau README.

### 18.2. Clone repository

```bash
git clone https://github.com/<organisasi>/planpulse-cli.git
cd planpulse-cli
git remote -v
git branch -a
```

URL di atas hanya contoh format; minta URL sebenarnya dari pengelola repository. Jangan membuat branch dasar baru tanpa koordinasi.

### 18.3. Setup environment lokal

```bash
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1

# Linux/macOS
source .venv/bin/activate

python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -c "import numpy, pandas, mariadb; print('Library siap')"
```

Salin `.env.example` menjadi `.env`, isi dengan konfigurasi MariaDB lokal, dan jangan mengunggahnya ke GitHub.

### 18.4. Ambil perubahan terbaru sebelum mulai task

```bash
git switch develop
git pull origin develop
```

Jika tim tidak memakai `develop`, lakukan hal yang sama pada `main`. Jangan memulai task dari branch lokal yang tertinggal jauh.

### 18.5. Buat branch untuk task sendiri

Satu branch mengerjakan satu issue/task:

```bash
git switch -c feature/PP-021-search-tasks
git switch -c fix/PP-032-status-validation
git switch -c docs/PP-052-contributor-guide
```

Jangan bekerja langsung di `main` atau `develop`. Pastikan branch aktif benar:

```bash
git branch --show-current
git status
```

### 18.6. Selama mengerjakan task

- Baca deskripsi issue dan acceptance criteria sebelum coding.
- Batasi perubahan pada ruang lingkup task; catat temuan lain sebagai issue terpisah.
- Ikuti struktur folder, schema MariaDB, format CSV, dan aturan penamaan pada README.
- Jika mengubah schema tabel atau format CSV, koordinasikan dengan anggota lain.
- Jangan commit `.env`, password, token, dump database, cache, virtual environment, atau data pribadi.
- Periksa perubahan sebelum commit:

```bash
git status
git diff
git diff --check
```

Jalankan skenario uji manual yang relevan (atau `python -m unittest discover -s tests -v` bila tersedia) dan catat keterbatasannya di deskripsi PR.

### 18.7. Stage dan commit

Hindari `git add .` otomatis; pilih file yang menjadi bagian task.

```bash
git add src/planpulse/search_sort.py
git status
git diff --cached
git commit -m "feat(search): implement task search for PP-021"
```

| Prefix | Kapan digunakan |
|---|---|
| `feat` | Menambah kemampuan/fungsi |
| `fix` | Memperbaiki bug |
| `test` | Menambah atau memperbaiki test |
| `docs` | Mengubah dokumentasi |
| `refactor` | Merapikan struktur tanpa mengubah perilaku |
| `chore` | Pekerjaan pemeliharaan umum |
| `build` | Konfigurasi build/dependency |

Buat commit kecil dan fokus; jangan memasukkan perubahan yang tidak berkaitan.

### 18.8. Push branch ke remote

```bash
git push -u origin feature/PP-021-search-tasks
```

Push berikutnya cukup `git push`. Push branch milik sendiri, bukan langsung ke `main`/`develop`. Jika ditolak, jangan memakai `--force`; ambil perubahan remote dan integrasikan sesuai kesepakatan tim.

### 18.9. Buat Pull Request di GitHub

- **Compare:** branch task milik sendiri. **Base:** `develop` (atau `main` bila tidak ada `develop`).
- Cantumkan ID task, misalnya `PP-021`.
- Jelaskan tujuan, perubahan utama, cara menguji, hasil uji, serta perubahan schema/format CSV/konfigurasi.
- Lampirkan screenshot/output terminal bila membantu.
- Minta review minimal 1 anggota, tanggapi komentar dengan commit tambahan, dan merge hanya setelah approval.

Template deskripsi PR:

```markdown
## Ringkasan
- Apa yang diubah?

## Task terkait
- PP-XXX

## Cara pengujian
1. ...
2. ...

## Hasil test
- [ ] Skenario uji berhasil
- [ ] Test belum tersedia (jelaskan alasannya)

## Dampak lain
- Schema database / format CSV:
- Konfigurasi:
- Risiko/catatan:
```

### 18.10. Sinkronkan branch saat task masih dikerjakan

```bash
git fetch origin
git switch feature/PP-021-search-tasks
git merge origin/develop
```

Selesaikan konflik bila ada, uji ulang, lalu push. Gunakan `rebase` hanya bila disepakati tim dan branch belum dipakai bersama. Jangan `git push --force` pada branch bersama.

### 18.11. Menangani merge conflict

1. Buka file yang konflik, cari penanda `<<<<<<<`, `=======`, `>>>>>>>`.
2. Gabungkan isi yang benar secara manual; jangan sekadar menghapus penanda.
3. Hapus semua penanda, lalu:

```bash
git add <file-yang-sudah-diperbaiki>
git commit
```

Jika tidak yakin, batalkan dulu:

```bash
git merge --abort
```

Minta bantuan pemilik file bila konflik menyangkut schema, format CSV, atau alur menu.

### 18.12. Setelah PR di-merge

```bash
git switch develop
git pull origin develop
git branch -d feature/PP-021-search-tasks
```

Buat branch baru untuk task berikutnya dari branch dasar yang sudah diperbarui.

### 18.13. Checklist singkat anggota sebelum mengirim PR

- [ ] Saya mengerjakan task pada branch sendiri, bukan `main`/`develop`.
- [ ] Branch dibuat dari branch dasar terbaru.
- [ ] Perubahan hanya mencakup scope task terkait.
- [ ] Tidak ada `.env`, credential, dump DB, atau data pribadi yang ter-stage.
- [ ] Skenario uji relevan sudah dijalankan; hasil/keterbatasannya dicatat.
- [ ] `git diff --check` tidak menunjukkan whitespace error.
- [ ] Commit message mengikuti Conventional Commits dan mencantumkan ID task.
- [ ] Branch sudah di-push dan PR dibuat ke target yang benar.
- [ ] Deskripsi PR menjelaskan perubahan dan cara pengujian.

**Catatan kebijakan tim:** pengelola repository perlu menetapkan URL clone, branch target PR (`develop` atau `main`), jumlah approval, perlindungan branch, dan apakah merge memakai merge commit, squash, atau rebase. README ini menjelaskan alur umum; keputusan tersebut harus mengikuti konfigurasi repository yang benar-benar digunakan tim.