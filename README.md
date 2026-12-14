# PlanPulse — Event & Task Monitoring (CLI)

> Sistem monitoring progres SOP/tugas Event Organizer (EO) berbasis **Python CLI, MariaDB, NumPy, pandas, dan GitHub**, diimplementasikan sesuai **SKPL PlanPulse Versi 1 (MVP)**.

Dokumen ini adalah rencana implementasi yang diturunkan langsung dari SKPL *Sistem Monitoring Event/Task — PlanPulse*. Seluruh kebutuhan MVP (FR-01 s.d. FR-12 dan 9 NFR berprioritas MVP), proses DFD, flowmap, kamus data, arsitektur, metodologi, dan jadwal mengikuti SKPL. Satu-satunya perubahan adalah **media antarmuka**: web diganti terminal (CLI), karena proyek ini dikerjakan dengan materi dasar pemrograman Python. Semua deviasi dicatat eksplisit di bagian 2.

## 1. Ringkasan proyek

**Pernyataan masalah (SKPL 1.2).** Progres SOP tiap divisi belum tercatat dan terpantau secara terpusat, sehingga koordinator sulit mengetahui status tugas, keterlambatan, dan kendala selama persiapan dan pelaksanaan event.

**Visi produk.** Sistem monitoring progres SOP/Task bagi event organizer untuk meningkatkan visibilitas, kontrol, dan kecepatan pelaporan pekerjaan tiap divisi.

### Dalam lingkup (In-Scope, Versi 1)

- Monitoring progres SOP per divisi dan per tugas.
- Update status, PIC, deadline, dan kendala.
- Rekap/laporan progres dan tugas selesai.
- Enam komponen utama SKPL 1.4: Dashboard Monitoring, Manajemen Tugas, Status & Kendala, Deadline & Notifikasi, Pelaporan, serta Manajemen Akun & Hak Akses. Ditambah Audit Trail (FR-03).

### Luar lingkup (Out-of-Scope)

- Pengelolaan keuangan dan pembayaran vendor.
- Manajemen registrasi/tiket peserta event.
- Otomasi penuh proses kerja di luar monitoring SOP.
- **Seluruh fitur Versi 2 (FR-13 s.d. FR-23, prioritas Optional di SKPL):** persetujuan perubahan penting, kolaborasi/komentar, tampilan client, dashboard owner, guest link vendor, informasi publik audience/sponsor/media partner/venue, dan notifikasi email SMTP. Fitur ini baru dikerjakan setelah MVP selesai dan hanya bila tim memutuskan demikian.

### Pengguna Versi 1 (SKPL 2.3)

Ketua EO/Project Manager, Koordinator Divisi, PIC/Staff Divisi, Admin/Tim Dokumentasi, dan Tim IT.

## 2. Batasan teknologi dan konsep pembelajaran

Implementasi wajib memprioritaskan konsep yang sudah dipelajari. Fitur SKPL tetap dipenuhi, tetapi dibangun dengan teknik dasar yang sudah diajarkan.

| Materi yang sudah dipelajari | Penerapan di PlanPulse |
|---|---|
| Tipe data | `int` (id, prioritas), `float` (persentase progres), `str`, `bool` (hasil login/validasi), `list` (daftar tugas), `tuple` (konstanta status), `dict` (satu baris data, hak akses role), `set` (ID unik), `datetime.date` (deadline) |
| Pengulangan | `while` untuk menu, validasi input, dan batas 3x percobaan login; `for` untuk menampilkan data, menghitung checklist, dan memeriksa deadline |
| Function dan procedure | Function mengembalikan nilai (`hitung_progres()`, `hash_password()`); procedure tanpa nilai balik (`tampilkan_menu_pm()`, `cetak_tabel()`) |
| Array (NumPy) | Array status, sisa hari ke deadline, dan jumlah tugas per divisi/status untuk dashboard dan tugas kritis |
| Array sorting | Sorting manual (insertion/bubble sort) untuk urutan deadline dan prioritas, dibandingkan dengan `np.argsort` |
| Array searching | Linear search (kata kunci) dan binary search (ID pada data terurut); `np.where`/`np.searchsorted` sebagai pembanding |
| Operasi file (`open` dan pandas) | `open()` untuk menyalin lampiran (`rb`/`wb`) dan log; pandas untuk `read_sql_query`, filter, `groupby`, `to_csv` |
| Database (MariaDB dan SQL dasar) | Seluruh entitas kamus data SKPL 5.4 disimpan dengan `INSERT`, `SELECT`, `UPDATE`, `DELETE`, `JOIN`, dan foreign key |
| Git dan GitHub | Clone, branch, commit, push, Pull Request, review |
| Module | Setiap lapisan dan proses DFD dipisah menjadi file `.py` yang saling di-`import` |

### Batasan implementasi

- **Bahasa:** Python 3.11+ (atau versi yang ditetapkan dosen/tim).
- **Antarmuka:** CLI dengan `input()` dan `print()`.
- **Database:** MariaDB, konektor `mariadb`, SQL dasar, 3NF (SKPL 9.3).
- **Library tambahan di luar materi** (diperlukan oleh SKPL, harus disetujui dosen/tim):
  - `hashlib` (bawaan Python) untuk hash password, sesuai kebutuhan autentikasi FR-12/NFR-SE-01.
  - `fpdf2` untuk ekspor PDF, sesuai FR-10 (PDF/CSV). Bila tidak disetujui, PDF dicatat sebagai deviasi dan CSV tetap dibuat.
  - `tabulate` (opsional) untuk tabel terminal.
- **Pengujian:** skenario manual per FR; `unittest` bila sudah diajarkan.
- **Hindari:** ORM, OOP/class, decorator, async, framework web, REST API, dan deployment.

### Catatan adaptasi (deviasi) dari SKPL

| Kebutuhan SKPL | Penanganan di versi CLI |
|---|---|
| Bab 2.1: sistem web yang diakses lewat browser | Aplikasi terminal. Tetap *standalone* dan terpusat pada satu database |
| NFR-PO-01: akses laptop, tablet, smartphone | Diganti: berjalan di OS apa pun yang memiliki Python dan terminal |
| NFR-PE-01: respons ≤ 2 detik untuk 95% request pada 500 pengguna bersamaan | Diganti: aplikasi single-user; uji **waktu eksekusi dashboard ≤ 2 detik pada 5.000 tugas** |
| Bab 9.2: Presentation Layer SPA/SSR dan RESTful API | Diganti: lapisan `cli/` (presentasi) → `services/` (bisnis) → `repositories/` (data). Pemisahan tiga tier tetap dipertahankan |
| Notifikasi "dalam aplikasi" (FR-08, V1) | Tabel `notifications`, ditampilkan saat login dan lewat menu Notifikasi |
| Password "terenkripsi" | Diimplementasikan sebagai **hash + salt** (bukan enkripsi yang bisa dibalik), praktik yang lebih tepat |
| Penyimpanan berkas lampiran di Object/File Storage (SKPL 9.3) | Folder `attachments/` di disk; path disimpan di tabel `task_attachments` |
| NFR-A-xx, NFR-IN-01 (SMTP) | Versi 2, tidak dikerjakan |

## 3. Arsitektur dan struktur program

SKPL 9.1 menetapkan **Modular Monolith berpola 3-Tier Layered Architecture**. Versi CLI mempertahankan pola ini dengan pendekatan **procedural dan modular** (tanpa class):

| Lapisan SKPL 9.2 | Padanan di CLI | Tanggung jawab dan kebutuhan |
|---|---|---|
| 1. Presentation Layer | `cli/` | Menu dan tampilan terminal; intuitif tanpa pelatihan intensif (NFR-US-01, NFR-US-02); umpan balik `[OK]`/`[GAGAL]` seketika (NFR-O-01) |
| 2. Application & Business Logic Layer | `services/` | Aturan bisnis, otorisasi berbasis role (FR-12, NFR-SE-01, NFR-SE-02), persentase progres (FR-01), tugas kritis (FR-08), pembuat laporan (FR-10) |
| 3. Data & Storage Layer | `repositories/` + MariaDB + folder `attachments/` | Semua SQL; entitas terstruktur dan riwayat (FR-03); lampiran penyelesaian (FR-05, FR-11) |

Aturan lapisan: `cli` hanya memanggil `services`; `services` hanya memanggil `repositories`; **SQL hanya boleh ada di `repositories/`**. Aturan ini memenuhi NFR-MA-01 (modular dan terdokumentasi, perbaikan satu fitur tidak mengganggu fitur lain).

```text
planpulse/
├── README.md
├── requirements.txt            # numpy, pandas, mariadb, fpdf2
├── .env.example                # konfigurasi tanpa password asli
├── .gitignore
├── database/
│   ├── schema.sql              # 11 tabel (bagian 5)
│   └── seed.sql                # akun demo per role + data dummy
├── attachments/                # berkas lampiran / bukti penyelesaian
├── data/
│   ├── samples/                # CSV contoh
│   └── exports/                # hasil laporan PDF/CSV
├── logs/
│   └── app.log                 # log teks aplikasi
├── src/
│   └── planpulse/
│       ├── __init__.py
│       ├── __main__.py         # titik mulai program
│       ├── config.py           # STATUS, PRIORITAS, URGENSI, ROLE_PERMISSIONS, BATAS_HARI
│       ├── cli/                # PRESENTATION
│       │   ├── tampilan.py     # cetak_tabel, pesan sukses/gagal
│       │   ├── menu_utama.py   # login dan pemilihan menu per role
│       │   ├── menu_pm.py
│       │   ├── menu_koordinator.py
│       │   ├── menu_pic.py
│       │   ├── menu_admin.py
│       │   └── menu_it.py
│       ├── services/           # BUSINESS LOGIC (satu file per proses DFD)
│       │   ├── auth.py         # 1.1
│       │   ├── akun.py         # 1.2, 1.3
│       │   ├── event_divisi.py # 2.1
│       │   ├── tugas.py        # 2.2, 2.3 (+ checklist, lampiran)
│       │   ├── status_kendala.py # 3.1, 3.2, 3.3
│       │   ├── audit.py        # FR-03
│       │   ├── monitoring.py   # 4.1, 4.2, 4.3 (NumPy)
│       │   ├── notifikasi.py   # 4.3, 4.4
│       │   └── laporan.py      # 5.1, 5.2, 5.3 (pandas)
│       ├── repositories/       # DATA (hanya SQL)
│       │   ├── koneksi.py
│       │   ├── user_repo.py
│       │   ├── event_repo.py
│       │   ├── division_repo.py
│       │   ├── task_repo.py    # tasks, checklists, attachments
│       │   ├── issue_repo.py
│       │   ├── history_repo.py
│       │   ├── notification_repo.py
│       │   └── report_repo.py
│       └── utils/
│           ├── validators.py
│           ├── search_sort.py  # linear/binary search, insertion sort
│           ├── file_handler.py # open(): salin lampiran, tulis log
│           └── keamanan.py     # hash_password, verifikasi
├── tests/
└── docs/                       # diagram DFD/flowmap, skenario demo
```

Nama file boleh disederhanakan, tetapi pemisahan tiga lapisan dan satu file per proses DFD sebaiknya dipertahankan.

### Pola alur program

```text
Mulai
  |
Login (while, maks. 3 percobaan)  -> services/auth.py (proses 1.1)
  |
Tampilkan notifikasi belum dibaca  -> proses 4.4
  |
Tampilkan menu sesuai role (while)
  |
Baca pilihan (input) -> periksa hak akses (ROLE_PERMISSIONS)
  |
cli memanggil services -> services memanggil repositories -> MariaDB / file
  |
Catat riwayat perubahan bila data tugas berubah (FR-03)
  |
Tampilkan [OK] Berhasil / [GAGAL] alasan (NFR-O-01)
  |
Kembali ke menu sampai Logout / Keluar
```

### Aturan penulisan untuk tim

1. Satu function mengerjakan satu tugas; nama function jelas (`hitung_progres_per_divisi`).
2. Gunakan `if/elif/else`, `for`, `while`; bedakan function (mengembalikan nilai) dan procedure (aksi/cetak).
3. SQL hanya di `repositories/`; gunakan **parameterized query**, jangan menggabungkan input ke string SQL.
4. Setiap fungsi yang mengubah data tugas wajib memanggil `audit.catat_perubahan()`.
5. Validasi input di `utils/validators.py` sebelum data masuk ke database.
6. Searching dan sorting harus terlihat dan dapat didemonstrasikan.
7. Operasi file hanya lewat `utils/file_handler.py`.
8. Jangan menyimpan password asli, token, atau `.env` di repository.
9. Komentar singkat pada setiap function: tujuan, parameter, nilai kembali, dan kode FR terkait.

## 4. Aktor, role, dan hak akses (SKPL 2.3, FR-12, NFR-SE-02)

Login memakai **akun individual** (FR-12). Role disimpan pada kolom `users.role` dan hak aksesnya pada tabel `role_permissions` sehingga Tim IT dapat mengelolanya (proses DFD 1.3).

| Role (nilai di DB) | Aktor SKPL | Karakteristik akses |
|---|---|---|
| `PM` | Ketua EO / Project Manager | Kontrol penuh: mengubah tugas, deadline, PIC, dan status |
| `KOORDINATOR` | Koordinator Divisi | Membuat dan mengelola tugas divisinya, memperbarui status dan kendala |
| `PIC` | PIC / Staff Divisi | Melihat tugasnya, memperbarui status, melaporkan kendala |
| `ADMIN` | Admin / Tim Dokumentasi | Baca saja untuk dokumentasi dan laporan; tidak mengubah data tugas |
| `IT` | Tim IT / Pengembang | Mengelola akun, role, dan hak akses |

### Matriks hak akses per kebutuhan

| Fitur (kebutuhan) | PM | KOORDINATOR | PIC | ADMIN | IT |
|---|:-:|:-:|:-:|:-:|:-:|
| Dashboard progres (FR-01) | ✔ semua | ✔ divisinya | – | – | – |
| Filter & pencarian tugas (FR-02) | ✔ | ✔ divisinya | – | – | – |
| Riwayat perubahan / audit trail (FR-03) | ✔ | – | – | ✔ baca | – |
| Kelola event & divisi (FR-04) | ✔ | ✔ | – | – | – |
| Buat tugas, PIC, deadline, checklist, lampiran (FR-05) | ✔ | ✔ divisinya | – | – | – |
| Lihat & terima tugas (FR-06) | ✔ | ✔ | ✔ miliknya | – | – |
| Ubah status tugas (FR-07) | ✔ | ✔ divisinya | ✔ miliknya | – | – |
| Deadline, notifikasi, tugas kritis (FR-08) | ✔ | ✔ | ✔ miliknya | – | – |
| Lapor kendala (FR-09) | ✔ | ✔ | ✔ | – | – |
| Tindak lanjut & eskalasi kendala (FR-09) | ✔ keputusan | ✔ tindak lanjut | – | – | – |
| Laporan progres/kendala/tugas selesai (FR-10) | ✔ | – | – | ✔ | – |
| Akses bukti & riwayat penyelesaian (FR-11) | ✔ | – | – | ✔ baca | – |
| Login (FR-12) | ✔ | ✔ | ✔ | ✔ | ✔ |
| Kelola akun, role, hak akses (FR-12) | – | – | – | – | ✔ |

Catatan matriks: sel untuk PM pada FR-11, serta Koordinator pada FR-02 dan FR-09 mengikuti DFD (Gambar 5.2, 5.4–5.7) karena tabel kebutuhan SKPL hanya menyebut aktor utama. Hal ini perlu dikonfirmasi tim (bagian 15).

Penegakan akses dilakukan di `services/` (bukan hanya di menu): setiap function sensitif memeriksa `ROLE_PERMISSIONS[role]` dan mengembalikan pesan `[GAGAL] Tidak berwenang`. `ADMIN` tidak pernah memanggil function yang menulis ke tabel `tasks` (NFR-SE-02).

## 5. Model data dan database MariaDB

Kamus data SKPL 5.4 memuat **7 entitas**: Pengguna, Event, Divisi, Tugas, Kendala, Riwayat Perubahan, dan Laporan. Karena SKPL 9.3 mewajibkan **3NF**, atribut berulang (checklist dan lampiran pada Tugas) dipecah menjadi tabel sendiri. DFD Level 1 menambah penyimpanan Notifikasi (D8) dan proses 1.3 membutuhkan penyimpanan hak akses. Hasilnya **11 tabel**:

| Tabel | Asal di SKPL | Kolom inti |
|---|---|---|
| `users` | D1 Pengguna | `user_id`, `nama`, `email`, `password_hash`, `salt`, `role`, `division_id`, `aktif` |
| `events` | D2 Event | `event_id`, `nama_event`, `tanggal`, `status` |
| `divisions` | D3 Divisi | `division_id`, `nama_divisi`, `coordinator_id` |
| `tasks` | D4 Tugas | `task_id`, `nama`, `deskripsi`, `event_id`, `division_id`, `pic_id`, `deadline`, `prioritas`, `status` |
| `task_checklists` | atribut *checklist* Tugas | `checklist_id`, `task_id`, `item`, `selesai` |
| `task_attachments` | atribut *lampiran* Tugas | `attachment_id`, `task_id`, `nama_file`, `path`, `diunggah_oleh`, `diunggah_pada` |
| `issues` | D5 Kendala | `issue_id`, `task_id`, `pelapor_id`, `deskripsi`, `urgensi`, `status_eskalasi`, `tindak_lanjut`, `dibuat` |
| `change_history` | D6 Riwayat Perubahan | `history_id`, `task_id`, `user_id`, `perubahan`, `waktu` |
| `reports` | D7 Laporan | `report_id`, `jenis`, `event_id`, `division_id`, `tgl_awal`, `tgl_akhir`, `format`, `file_path`, `dibuat_oleh`, `dibuat_pada` |
| `notifications` | D8 Notifikasi | `notification_id`, `user_id`, `task_id`, `tipe`, `pesan`, `dibaca`, `dibuat` |
| `role_permissions` | proses 1.3 | `role`, `fitur` (primary key gabungan) |

### Catatan desain mengikuti SKPL

- Kamus data **Divisi** tidak memuat `event_id`, sehingga divisi dapat dipakai ulang di banyak event. Keterkaitan event–divisi terjadi pada **Tugas** (`tasks.event_id` dan `tasks.division_id`).
- Kolom `users.division_id` memenuhi atribut *divisi* pada Pengguna. Karena `divisions.coordinator_id` menunjuk `users`, relasi ini bersifat melingkar: buat `users` dahulu, lalu tambahkan foreign key dengan `ALTER TABLE` setelah `divisions` ada.
- `issues.tindak_lanjut`, `change_history`, dan `notifications` diturunkan dari aliran data DFD proses 3.3, 2.x/3.x, dan 4.3/4.4.
- Berkas lampiran disimpan di folder `attachments/`; database hanya menyimpan path (SKPL 9.3, agar query tetap cepat).

### Nilai baku

| Atribut | Nilai | Sumber |
|---|---|---|
| Status tugas | `Belum Dimulai`, `Sedang Dikerjakan`, `Selesai`, `Tertunda` | FR-07 |
| Prioritas tugas | `Rendah`, `Sedang`, `Tinggi` | usulan; SKPL tidak merinci (bagian 15) |
| Urgensi kendala | `Rendah`, `Sedang`, `Tinggi` | usulan; FR-09 hanya menyebut "tingkat urgensi" |
| Status eskalasi | `Dilaporkan`, `Ditindaklanjuti`, `Dieskalasi`, `Selesai` | usulan; FR-09 menyatakan kriteria disepakati tim |
| Status event | `Persiapan`, `Berjalan`, `Selesai` | usulan |
| Jenis laporan | `Progres`, `Kendala`, `Tugas Selesai` | FR-10 |
| Batas "mendekati deadline" | 3 hari (`BATAS_HARI` di `config.py`) | usulan; FR-08 tidak merinci |

Semua nilai disimpan sebagai `tuple` di `config.py` dan dipakai oleh validator, sehingga mudah diubah setelah tim bersepakat.

### Aturan pengolahan data

- Primary key `INT AUTO_INCREMENT`; tampilkan di CLI dalam format rapi (mis. `T-012`).
- Gunakan `DATE` untuk tanggal/deadline, `DATETIME` untuk waktu riwayat dan notifikasi.
- Gunakan foreign key; pertimbangkan `ON DELETE RESTRICT` agar data yang masih dipakai tidak terhapus. Data historis tidak dihapus oleh staf biasa; akun diberi `aktif = 0` (nonaktif), bukan dihapus.
- Terapkan `INSERT`, `SELECT`, `UPDATE`, `DELETE`, `JOIN` hanya di `repositories/`, dengan parameterized query.
- Tutup cursor dan koneksi setelah selesai; tampilkan pesan jelas bila koneksi gagal.
- NumPy untuk operasi array numerik; pandas untuk laporan; keduanya bukan pengganti database.

### Contoh penerapan array, searching, sorting, dan file

- **Array NumPy (FR-01):** `status = np.array([...])`; `np.mean(status == "Selesai") * 100` untuk persentase; `np.unique(status, return_counts=True)` untuk rekap per status; `np.unique(division_ids)` lalu masking untuk progres per divisi.
- **Tugas kritis (FR-08):** `sisa = np.array([(deadline - hari_ini).days ...])`; terlambat `np.where((sisa < 0) & belum_selesai)`; mendekati `np.where((sisa >= 0) & (sisa <= BATAS_HARI) & belum_selesai)`.
- **Sorting:** `insertion_sort(data, key)` untuk mengurutkan tugas kritis menurut deadline lalu prioritas; bandingkan dengan `np.argsort`.
- **Searching (FR-02):** `linear_search_keyword()` (cocok sebagian, tidak peka huruf besar/kecil); `binary_search_id()` pada ID terurut.
- **Pandas (FR-10):** `pd.read_sql_query` + `JOIN` → filter event/divisi/periode → `groupby("divisi")` → `to_csv`.
- **Open:** salin lampiran dengan `open(src, "rb")` dan `open(dst, "wb")`; tulis log aktivitas dengan mode `"a"`.

Pilih algoritma sorting/searching sesuai yang diajarkan di kelas. Jika memakai fungsi bawaan NumPy/pandas, jelaskan fungsinya dan pastikan dosen mengizinkannya.

## 6. Pemetaan proses DFD ke program

DFD SKPL (Bab 5) menjadi acuan utama struktur `services/`. Setiap subproses menjadi satu atau beberapa function.

### Proses dan subproses (Tabel 5.2 dan Level 2)

| No | Proses / subproses | Kebutuhan | Module | Fungsi inti |
|---|---|---|---|---|
| 1.1 | Autentikasi Pengguna | FR-12 | `services/auth.py` | `login()`, `verifikasi_password()`, `ambil_hak_akses()` |
| 1.2 | Kelola Akun | FR-12 | `services/akun.py` | `tambah_akun()`, `ubah_akun()`, `nonaktifkan_akun()` |
| 1.3 | Kelola Role & Hak Akses | FR-12 | `services/akun.py` | `ubah_role()`, `atur_hak_akses()` |
| 2.1 | Kelola Event & Divisi | FR-03, FR-04 | `services/event_divisi.py` | `tambah_event()`, `ubah_event()`, `tambah_divisi()`, `set_koordinator()` |
| 2.2 | Kelola Tugas & PIC | FR-03, FR-05 | `services/tugas.py` | `buat_tugas()`, `ubah_tugas()`, `tambah_checklist()`, `tambah_lampiran()` |
| 2.3 | Tampilkan Daftar Tugas | FR-06 | `services/tugas.py` | `daftar_tugas_pic()`, `detail_tugas()` |
| 3.1 | Perbarui Status Tugas | FR-03, FR-07 | `services/status_kendala.py` | `ubah_status()` |
| 3.2 | Catat Kendala | FR-09 | `services/status_kendala.py` | `catat_kendala()` (membuat notifikasi koordinator) |
| 3.3 | Tindak Lanjut & Eskalasi | FR-03, FR-09 | `services/status_kendala.py` | `tindak_lanjut()`, `eskalasi()` |
| 4.1 | Tampilkan Dashboard Progres | FR-01 | `services/monitoring.py` | `hitung_progres_total()`, `hitung_progres_per_divisi()`, `rekap_status()` |
| 4.2 | Filter & Cari Tugas | FR-02 | `services/monitoring.py` + `utils/search_sort.py` | `filter_tugas()`, `cari_tugas()` |
| 4.3 | Periksa Deadline & Tugas Kritis | FR-08 | `services/monitoring.py`, `services/notifikasi.py` | `cari_tugas_kritis()`, `buat_notifikasi_deadline()` |
| 4.4 | Tampilkan Notifikasi | FR-08, FR-09 | `services/notifikasi.py` | `notifikasi_belum_dibaca()`, `tandai_dibaca()` |
| 5.1 | Susun Laporan Progres | FR-10 | `services/laporan.py` | `susun_laporan()` (pandas) |
| 5.2 | Ekspor Laporan (PDF/CSV) | FR-10 | `services/laporan.py` | `ekspor_csv()`, `ekspor_pdf()` |
| 5.3 | Tampilkan Bukti & Riwayat Penyelesaian | FR-11 | `services/laporan.py` | `tampilkan_bukti()`, `tampilkan_riwayat()` |

### Penyimpanan data (Tabel 5.3)

| Kode | Penyimpanan | Tabel | Ditulis oleh | Dibaca oleh |
|---|---|---|---|---|
| D1 | Pengguna | `users`, `role_permissions` | 1.2, 1.3 | 1.1, 2.2 |
| D2 | Event | `events` | 2.1 | 5.1 |
| D3 | Divisi | `divisions` | 2.1 | 4.1 |
| D4 | Tugas | `tasks`, `task_checklists`, `task_attachments` | 2.2, 3.1 | 2.3, 4.x, 5.x |
| D5 | Kendala | `issues` | 3.2, 3.3 | 5.1 |
| D6 | Riwayat Perubahan | `change_history` | 2.x, 3.x | 5.3 |
| D7 | Laporan | `reports` | 5.1 | 5.2 |
| D8 | Notifikasi | `notifications` | 3.2, 3.3, 4.3 | 4.4 |

### Data masuk/keluar per aktor (Tabel 5.1) menjadi menu

| Aktor | Data masuk ke sistem | Data keluar dari sistem |
|---|---|---|
| Ketua EO / PM | kredensial login; data event & divisi; perubahan tugas; permintaan dashboard & laporan; keputusan eskalasi | hak akses & menu; dashboard progres; daftar tugas kritis/terlambat; notifikasi kendala & eskalasi; laporan progres |
| Koordinator Divisi | kredensial login; data event & divisi; data tugas & PIC; tindak lanjut kendala; permintaan dashboard & filter | hak akses & menu; dashboard progres divisi; notifikasi kendala; notifikasi tugas kritis |
| PIC / Staff | kredensial login; pembaruan status tugas; laporan kendala | hak akses & menu; daftar tugas; notifikasi deadline; konfirmasi pembaruan |
| Admin / Dokumentasi | kredensial login; permintaan laporan; permintaan bukti penyelesaian | hak akses & menu; laporan progres; bukti & riwayat penyelesaian |
| Tim IT | data akun & role | konfirmasi pengelolaan akun |

## 7. Alur proses dan menu CLI

### Flowmap SKPL (Bab 4) versi terminal

| Flowmap | Alur | Menu CLI |
|---|---|---|
| 4.1 Pembuatan & penugasan tugas SOP (FR-04–FR-06) | Ketua EO/Koordinator menyiapkan event & divisi → sistem menyimpan → Koordinator membuat tugas dan menetapkan PIC → sistem menyimpan penugasan → PIC melihat dan menerima tugas | PM/Koordinator: *Kelola Event & Divisi*, *Buat Tugas*; PIC: *Tugas Saya* |
| 4.2 Pembaruan status & pelaporan kendala (FR-07, FR-09) | PIC memperbarui status dan melaporkan kendala → sistem menyimpan → Koordinator menerima dan menindaklanjuti → Ketua EO meninjau dan menindaklanjuti eskalasi | PIC: *Update Status*, *Lapor Kendala*; Koordinator: *Tindak Lanjut*; PM: *Eskalasi* |
| 4.3 Monitoring progres & tugas kritis (FR-01, FR-02, FR-08) | Ketua EO membuka dashboard → sistem menampilkan progres dan tugas kritis → memfilter/mencari → meninjau tugas terlambat/mendekati deadline | PM: *Dashboard*, *Filter/Cari*, *Tugas Kritis* |
| 4.4 Pelaporan progres (FR-10) | Pengguna memilih event/divisi/periode → sistem menyusun laporan → laporan diunduh (PDF/CSV) | PM/Admin: *Laporan* |
| 4.5 Manajemen akun & hak akses (FR-12) | Tim IT membuat akun, menetapkan role dan hak akses → sistem menyimpan → pengguna login → sistem memverifikasi dan menampilkan halaman utama | IT: *Kelola Akun*; semua: *Login* |

> Catatan: pada gambar flowmap 4.5, swimlane aktor pembuat akun tertulis "Ketua EO / PM", sedangkan teks SKPL dan FR-12 menyebut **Tim IT**. Implementasi mengikuti teks dan FR-12 (Tim IT). Sebaiknya gambar flowmap dikoreksi di SKPL.

### Contoh menu

```text
=== PLANPULSE ===
1. Login
0. Keluar

(PM)
1. Dashboard                   6. Kendala & Eskalasi
2. Filter / Cari Tugas         7. Laporan (PDF/CSV)
3. Tugas Kritis / Terlambat    8. Riwayat Perubahan (Audit Trail)
4. Kelola Event & Divisi       9. Notifikasi
5. Kelola Tugas                0. Logout

(Koordinator)  1.Dashboard Divisi 2.Buat Tugas 3.Tugas Divisi 4.Update Status
               5.Tindak Lanjut Kendala 6.Filter/Cari 7.Notifikasi 0.Logout
(PIC)          1.Tugas Saya 2.Update Status 3.Update Checklist 4.Lapor Kendala
               5.Notifikasi 0.Logout
(Admin)        1.Progres 2.Bukti & Riwayat Penyelesaian 3.Laporan 0.Logout
(IT)           1.Tambah Akun 2.Ubah Akun 3.Ubah Role & Hak Akses
               4.Nonaktifkan Akun 0.Logout
```

Contoh dashboard (FR-01):

```text
=== DASHBOARD ===
Progres keseluruhan : 42.5 %
Rekap status        : Belum 8 | Sedang 12 | Selesai 17 | Tertunda 3
Progres per divisi  : Acara 60.0 % | Humas 35.0 % | Logistik 30.0 %
Tugas terlambat     : 4 | Mendekati deadline (<= 3 hari): 5
```

Seluruh aksi menampilkan umpan balik seketika `[OK] Berhasil` / `[GAGAL] alasan` (NFR-O-01) dan meminta konfirmasi untuk aksi destruktif. Antarmuka dirancang agar dikuasai dalam **kurang dari 15 menit orientasi** (NFR-US-01): menu bernomor, teks petunjuk singkat, dan pesan kesalahan yang jelas.

## 8. Backlog implementasi — selaras dengan SKPL

Task disusun per proses DFD. Kolom FR/NFR pada tiap task menunjukkan kebutuhan SKPL yang dipenuhi.

### EPIC 0 — Persiapan

- [x] **PP-001 — Inisialisasi repository dan struktur 3 lapisan**
  - Buat folder `cli/`, `services/`, `repositories/`, `utils/`, `database/`, `attachments/`, `data/`, `logs/`, `docs/`.
  - Acceptance: program dijalankan dan menampilkan menu awal.
- [x] **PP-002 — Setup Python dan library**
  - `requirements.txt` berisi numpy, pandas, mariadb, fpdf2; dokumentasikan venv.
  - Acceptance: semua library dapat di-import.
- [x] **PP-003 — Git hygiene** — `.gitignore` (`.venv`, `.env`, `__pycache__`, `attachments/`, `data/exports/`, `logs/`), `.env.example`.
  - Acceptance: file lokal dan rahasia tidak ikut commit.
- [x] **PP-004 — Konstanta dan config** (`config.py`: STATUS, PRIORITAS, URGENSI, BATAS_HARI, ROLE_PERMISSIONS sebagai `tuple`/`dict`).
  - Acceptance: tidak ada nilai status ditulis berulang di kode.

### EPIC 1 — Fondasi data: tipe data, file, database (NFR-MA-01)

- [x] **PP-010 — Schema MariaDB 11 tabel** (`database/schema.sql`, 3NF, foreign key).
  - Acceptance: seluruh tabel terbentuk tanpa error; relasi melingkar `users`↔`divisions` ditangani dengan `ALTER TABLE`.
- [x] **PP-011 — Koneksi Python ke MariaDB** (`repositories/koneksi.py`, baca `.env`, tangani error).
  - Acceptance: koneksi sukses/gagal menampilkan pesan jelas.
- [x] **PP-012 — Repository CRUD** untuk setiap tabel dengan parameterized query.
  - Acceptance: data tersimpan dan terbaca kembali setelah program ditutup.
- [x] **PP-013 — Seed data** (`seed.sql`): satu akun demo per role, 2 event, 4 divisi, ±30 tugas, beberapa kendala.
  - Acceptance: seluruh skenario demo dapat dijalankan dari data seed.
- [x] **PP-014 — Validators** (`validators.py`: tidak kosong, tanggal `YYYY-MM-DD`, nilai dalam `tuple` baku, ID ada).
  - Acceptance: input salah ditolak dan diulang dengan `while`.
- [x] **PP-015 — File handler** (`file_handler.py`: tulis log dengan `open(..., "a")`, salin file dengan `rb`/`wb`).
  - Acceptance: log bertambah; berkas tersalin utuh.

### EPIC 2 — Proses 1.0 Login dan Kelola Akun/Hak Akses (FR-12, NFR-SE-01, NFR-SE-02)

- [x] **PP-020 — Hash password** (`keamanan.py`: `hashlib.pbkdf2_hmac` + salt acak).
  - Acceptance: password di database tidak terbaca; hash berbeda untuk password yang sama (salt).
- [x] **PP-021 — Autentikasi (1.1)**: login email+password, maksimal 3 percobaan (loop), akun nonaktif ditolak, kembalikan `dict` user dan hak akses.
  - Acceptance: login benar masuk menu sesuai role; 3 kali salah kembali ke menu awal.
- [x] **PP-022 — Kelola akun (1.2)**: tambah, ubah, nonaktifkan (menu IT).
  - Acceptance: email unik; akun nonaktif tidak bisa login; tidak ada hapus permanen.
- [x] **PP-023 — Kelola role & hak akses (1.3)**: ubah role pengguna dan isi `role_permissions`.
  - Acceptance: perubahan hak akses langsung memengaruhi menu pengguna pada login berikutnya.
- [x] **PP-024 — Penegakan hak akses di services**: setiap function sensitif memeriksa role.
  - Acceptance: PIC tidak dapat membuka laporan; ADMIN tidak dapat mengubah data tugas.

### EPIC 3 — Proses 2.0 Kelola Event, Divisi, Tugas, dan PIC (FR-04, FR-05, FR-06)

- [x] **PP-030 — Kelola event & divisi (2.1)**: tambah/ubah/tampil event (nama, tanggal, status) dan divisi beserta koordinator.
  - Acceptance: koordinator harus pengguna aktif berrole `KOORDINATOR`; perubahan tercatat di riwayat.
- [x] **PP-031 — Buat & ubah tugas SOP (2.2)**: nama, deskripsi, event, divisi, PIC, deadline, prioritas.
  - Acceptance: Koordinator hanya dapat membuat tugas di divisinya; PM dapat semua; PIC harus pengguna aktif.
- [ ] **PP-032 — Checklist tugas**: item bebas per tugas agar sesuai format SOP tiap divisi; tandai selesai.
  - Acceptance: jumlah item tidak dibatasi; persentase checklist dapat dihitung.
- [ ] **PP-033 — Lampiran tugas**: salin berkas ke `attachments/` dengan `open`, simpan path di `task_attachments`.
  - Acceptance: berkas dapat dibuka kembali; path tersimpan; file tidak ada → pesan jelas.
- [ ] **PP-034 — Lihat & terima tugas (2.3)**: daftar dan detail tugas PIC (nama, deskripsi, deadline, prioritas, divisi).
  - Acceptance: PIC hanya melihat tugas miliknya.

### EPIC 4 — Proses 3.0 Update Status dan Kendala (FR-03, FR-07, FR-09)

- [x] **PP-040 — Perbarui status (3.1)**: empat status baku; PIC hanya tugasnya, Koordinator divisinya.
  - Acceptance: setiap perubahan menulis `change_history` (pengguna + timestamp) dan baris log.
- [x] **PP-041 — Catat kendala (3.2)**: deskripsi, urgensi, pelapor; buat notifikasi bagi koordinator divisi terkait.
  - Acceptance: kendala tersimpan dan notifikasi muncul pada login koordinator.
- [x] **PP-042 — Tindak lanjut & eskalasi (3.3)**: Koordinator mengisi tindak lanjut; eskalasi ke PM dengan status tercatat; PM memberi keputusan.
  - Acceptance: status eskalasi dapat ditelusuri; notifikasi eskalasi sampai ke PM.
- [x] **PP-043 — Audit trail (FR-03)**: `audit.catat_perubahan()` dipanggil dari semua perubahan tugas; menu *Riwayat Perubahan* (PM, ADMIN baca).
  - Acceptance: riwayat menampilkan siapa, apa, kapan; tidak dapat diubah/dihapus dari CLI.

### EPIC 5 — Proses 4.0 Monitoring Dashboard dan Deadline (FR-01, FR-02, FR-08, NFR-PE-02)

- [x] **PP-050 — Array NumPy untuk monitoring**: array status, sisa hari, ID divisi.
  - Acceptance: hasil cocok dengan hitungan manual pada data seed.
- [x] **PP-051 — Dashboard (4.1)**: progres keseluruhan, per divisi, rekap status.
  - Acceptance: benar untuk data kosong (tidak ada pembagian nol) dan berisi; Koordinator hanya melihat divisinya.
- [x] **PP-052 — Searching (4.2)**: linear search kata kunci; binary search ID.
  - Acceptance: ditemukan/tidak ditemukan ditangani; binary search memakai data terurut.
- [x] **PP-053 — Sorting**: insertion sort manual (deadline, prioritas) dan pembanding `np.argsort`.
  - Acceptance: urutan benar; data sumber tidak berubah tanpa simpan.
- [x] **PP-054 — Filter (4.2)**: divisi, PIC, status, deadline.
  - Acceptance: kombinasi filter + kata kunci menghasilkan irisan yang benar.
- [x] **PP-055 — Periksa deadline & tugas kritis (4.3)**: daftar belum selesai, terlambat, mendekati deadline; buat notifikasi.
  - Acceptance: tugas `Selesai` tidak pernah ditandai terlambat; notifikasi tidak dobel pada hari yang sama.
- [x] **PP-056 — Tampilkan notifikasi (4.4)**: tampil saat login dan di menu; tandai dibaca.
  - Acceptance: PIC melihat notifikasi deadline, Koordinator/PM melihat kendala dan eskalasi.

### EPIC 6 — Proses 5.0 Pelaporan dan Akses Bukti (FR-10, FR-11)

- [x] **PP-060 — Susun laporan (5.1)**: pandas `read_sql_query` + `JOIN`; filter event/divisi/periode; rekap progres, kendala, tugas selesai.
  - Acceptance: isi laporan sama dengan data database.
- [x] **PP-061 — Ekspor CSV (5.2)**: `to_csv` ke `data/exports/`; catat ke tabel `reports`.
  - Acceptance: header benar, file tidak menimpa laporan lama (nama berstempel waktu).
- [x] **PP-062 — Ekspor PDF (5.2)**: `fpdf2` untuk tabel ringkasan.
  - Acceptance: PDF terbuka dan memuat data yang sama dengan CSV.
- [x] **PP-063 — Bukti & riwayat penyelesaian (5.3)**: ADMIN melihat status, riwayat, dan lampiran **hanya baca**.
  - Acceptance: tidak ada menu ubah/hapus untuk ADMIN.

### EPIC 7 — NFR, integrasi, dan dokumentasi

- [x] **PP-070 — Uji kecepatan (NFR-PE-01/PE-02)**: seed 5.000 tugas, ukur dashboard dan filter dengan `time.perf_counter()`.
  - Acceptance: fitur utama ≤ 2 detik.
- [ ] **PP-071 — Umpan balik dan kemudahan (NFR-O-01, NFR-US-01/02)**: seragamkan pesan `[OK]/[GAGAL]`; uji orientasi dengan 2–3 orang di luar tim.
  - Acceptance: pengguna baru menyelesaikan skenario update status dalam < 15 menit orientasi.
- [ ] **PP-072 — Integrasi seluruh module**: hubungkan menu per role ke services.
  - Acceptance: alur utama berjalan dari login sampai laporan.
- [ ] **PP-073 — Uji penerimaan dan demonstrasi**: satu skenario per FR (bagian 12) + uji hak akses.
  - Acceptance: 12 FR lulus.
- [ ] **PP-074 — Dokumentasi**: lengkapi Bab 9 (arsitektur, UI, database), Bab 10 (implementasi), Bab 11 (pengujian) SKPL; catat deviasi web → CLI.
  - Acceptance: anggota lain dapat menjalankan proyek dari README.

## 9. Metodologi dan jadwal (SKPL Bab 6 dan 7)

Metodologi: **Agile Scrum** dengan strategi rilis MVP. Fitur internal Versi 1 diselesaikan dahulu sebelum Versi 2 dipertimbangkan.

| Periode | Sprint (SKPL) | Task | Hasil yang diharapkan |
|---|---|---|---|
| Minggu 1 | Sprint Planning & Backlog | PP-001–004, PP-010–015 | Backlog prioritas, schema database, struktur proyek, data seed |
| Minggu 2 | Sprint 1 — Core System & Roles | PP-020–024, PP-030–034 | Login, role/hak akses, event/divisi, tugas, PIC berjalan |
| Minggu 3 | Sprint 2 — Tracking & Dashboard | PP-040–042, PP-050–056 | Status, kendala, eskalasi, deadline, notifikasi, dashboard |
| Minggu 4 | Sprint 3 — Reporting & Finalization | PP-043, PP-060–063, PP-070–074 | Audit trail, laporan PDF/CSV, bukti, pengujian, dokumentasi |
| Akhir | Sprint Review & Retrospective | – | Evaluasi MVP bersama dosen/klien; tag `v1.0` |

**Anggaran (SKPL Bab 8):** Rp0. Python, VS Code, MariaDB, GitHub, dan diagrams.net semuanya gratis; basis data dan pengujian di perangkat tim.

### Saran pembagian anggota

| Anggota | Fokus |
|---|---|
| Naya | Repo, schema, koneksi, EPIC 2 (login, akun, hak akses), modul IT |
| Fadli | EPIC 3 (event, divisi, tugas, checklist, lampiran), menu Koordinator |
| Raihan | EPIC 4 (status, kendala, eskalasi, audit), notifikasi, menu PIC |
| Azka | EPIC 5 (NumPy, search/sort, filter), EPIC 6 (laporan), pengujian, menu PM/Admin |

Setiap anggota tetap menulis sebagian function dasar (loop, function, file) agar materi terpenuhi merata.

## 10. Strategi Git, branch, dan commit

### Branch

- `main`: stabil; hanya menerima perubahan yang sudah direview.
- `develop`: integrasi sprint (opsional).
- `feature/PP-xxx-nama`, `fix/PP-xxx-nama`, `docs/PP-xxx-nama`: satu task per branch.
- Tidak ada push langsung ke `main`; semua lewat Pull Request dengan minimal 1 reviewer.

### Format commit (Conventional Commits)

```text
<type>(<scope>): <ringkasan imperatif>

Refs: PP-xxx
```

Type: `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `build`, `chore`.

### Contoh urutan commit

| Urutan | Commit message | Isi |
|---|---|---|
| 1 | `chore: initialize PlanPulse CLI repository` | Struktur 3 lapisan, ignore |
| 2 | `build: add numpy pandas mariadb fpdf2 requirements` | Dependency |
| 3 | `feat(database): add schema with 11 tables` | PP-010 |
| 4 | `feat(database): add connection and repositories` | PP-011–012 |
| 5 | `feat(auth): add login with hashed password` | PP-020–021 |
| 6 | `feat(accounts): manage accounts roles and permissions` | PP-022–024 |
| 7 | `feat(events): manage events and divisions` | PP-030 |
| 8 | `feat(tasks): manage tasks pic checklist attachments` | PP-031–034 |
| 9 | `feat(tracking): update status and record issues` | PP-040–042 |
| 10 | `feat(audit): record change history` | PP-043 |
| 11 | `feat(search): linear and binary search` | PP-052 |
| 12 | `feat(sort): insertion sort for tasks` | PP-053 |
| 13 | `feat(monitor): dashboard and critical tasks with numpy` | PP-050–051, PP-055 |
| 14 | `feat(notify): deadline and issue notifications` | PP-056 |
| 15 | `feat(reports): export csv and pdf` | PP-060–062 |
| 16 | `feat(evidence): read-only evidence for admin` | PP-063 |
| 17 | `test: performance and acceptance scenarios` | PP-070–073 |
| 18 | `docs: complete readme and srs chapters 9-11` | PP-074 |

### Tag rilis

`v0.1` (akhir Sprint 1), `v0.2` (akhir Sprint 2), `v1.0` (MVP).

### Checklist setiap PR

- [ ] Terhubung dengan issue `PP-xxx` dan kode FR/NFR terkait.
- [ ] Scope kecil dan satu tujuan.
- [ ] SQL hanya di `repositories/`, parameterized query.
- [ ] Hak akses diuji untuk role terkait.
- [ ] Perubahan data tugas tercatat di `change_history`.
- [ ] Tidak ada credential atau data pribadi.
- [ ] Skenario uji relevan berhasil; schema/seed diperbarui bila berubah.
- [ ] README/dokumentasi diperbarui bila perilaku berubah.

## 11. Definition of Done

Sebuah task dianggap selesai bila:

1. Acceptance criteria task terpenuhi dan kode FR/NFR terkait tertulis di komentar/PR.
2. Implementasi memakai konsep yang dipelajari: tipe data, pengulangan, function/procedure, NumPy, sorting, searching, file, database, module.
3. Input divalidasi; pesan salah/tidak ditemukan jelas.
4. Hak akses sesuai matriks bagian 4.
5. Data di MariaDB bertahan setelah aplikasi ditutup; password tersimpan sebagai hash.
6. Perubahan data tugas tercatat pada riwayat.
7. Skenario uji relevan telah dijalankan.
8. Tidak ada file sementara atau rahasia yang ter-commit.
9. PR direview dan di-merge.

**Definition of Done proyek (MVP):** 12 FR berjalan di CLI; 9 NFR MVP terpenuhi atau terdokumentasi sebagai deviasi (bagian 2); seed data dan akun demo tiap role tersedia; Bab 9–11 SKPL terisi; tag `v1.0` dibuat.

## 12. Rencana pengujian dan kriteria penerimaan

### Uji fungsional (satu skenario minimum per kebutuhan)

| Kebutuhan | Skenario | Hasil yang diharapkan |
|---|---|---|
| FR-01 | PM membuka dashboard | Persentase keseluruhan, per divisi, dan rekap status sesuai hitungan manual |
| FR-02 | Filter divisi + status, lalu cari kata kunci | Hanya tugas yang cocok tampil; kosong → pesan |
| FR-03 | PIC mengubah status; PM membuka riwayat | Baris riwayat berisi tugas, pengguna, perubahan, timestamp |
| FR-04 | PM membuat event dan divisi, set koordinator | Tersimpan; koordinator tervalidasi |
| FR-05 | Koordinator membuat tugas lengkap + checklist + lampiran | Semua atribut tersimpan; lampiran terbuka |
| FR-06 | PIC login | Hanya tugas miliknya, dengan deadline dan prioritas |
| FR-07 | PIC ubah status ke empat nilai | Tersimpan dan tercatat riwayat |
| FR-08 | Tugas lewat/hari ini/3 hari lagi/selesai | Diklasifikasi benar; notifikasi muncul saat login |
| FR-09 | PIC lapor kendala → Koordinator tindak lanjut → eskalasi ke PM | Status eskalasi tercatat dan dapat ditelusuri; notifikasi sampai |
| FR-10 | PM/Admin pilih event/divisi/periode, ekspor PDF dan CSV | File terbentuk, isi sama dengan data, tercatat di `reports` |
| FR-11 | Admin membuka bukti dan riwayat | Dapat dibaca; tidak ada opsi ubah |
| FR-12 | Login benar/salah 3x; IT membuat akun dan mengganti role | Akses sesuai role; akun nonaktif ditolak |

### Uji non-fungsional (NFR MVP)

| NFR | Pengujian | Kriteria |
|---|---|---|
| NFR-PE-01, NFR-PE-02 | Seed 5.000 tugas; ukur dashboard dan filter | ≤ 2 detik (deviasi CLI, bagian 2) |
| NFR-US-01, NFR-US-02 | 2–3 pengguna baru mencoba update status tanpa pelatihan | Berhasil dalam < 15 menit orientasi |
| NFR-O-01 | Setiap aksi simpan/ubah | Muncul `[OK]` atau `[GAGAL]` seketika |
| NFR-SE-01 | Cek tabel `users`; coba akses fitur tanpa hak | Password berupa hash+salt; akses ditolak |
| NFR-SE-02 | Admin mencoba mengubah tugas | Tidak ada jalur ubah; function menolak |
| NFR-PO-01 | Jalankan di Windows dan Linux/macOS | Berjalan (deviasi: bukan browser) |
| NFR-MA-01 | Tinjau struktur modul | Tiga lapisan terpisah; satu file per proses DFD; terdokumentasi |

### Uji hak akses dan negatif

- PIC membuka menu laporan → ditolak. PIC mengubah tugas orang lain → ditolak.
- Koordinator membuat tugas di divisi lain → ditolak.
- Input kosong, tanggal salah format, ID tidak ada, status di luar daftar, email duplikat, koneksi database gagal, file lampiran tidak ada, dataset kosong → pesan jelas, program tidak berhenti mendadak.

**Catatan:** pengujian mencakup prototipe CLI single-user. Beban 500 pengguna bersamaan dan ketersediaan layanan produksi tidak diuji.

## 13. Setup developer

### Persiapan aplikasi

Pastikan Python dan MariaDB Server sudah terpasang.

```bash
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1

# Linux/macOS
source .venv/bin/activate

python -m pip install --upgrade pip
python -m pip install numpy pandas mariadb fpdf2
```

Bila ada `requirements.txt`: `python -m pip install -r requirements.txt`.

### Setup database MariaDB

1. Jalankan MariaDB lokal atau gunakan server pengembangan tim.
2. Buat database dan user khusus aplikasi (bukan `root`) dengan hak hanya pada `planpulse_db`.
3. Jalankan `database/schema.sql`, lalu `database/seed.sql`.

Rancangan awal `schema.sql` (ringkas; lengkapi sesuai bagian 5):

```sql
CREATE DATABASE planpulse_db;
USE planpulse_db;

CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    nama VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(128) NOT NULL,
    salt VARCHAR(32) NOT NULL,
    role VARCHAR(20) NOT NULL,
    division_id INT NULL,
    aktif TINYINT(1) NOT NULL DEFAULT 1
);

CREATE TABLE events (
    event_id INT AUTO_INCREMENT PRIMARY KEY,
    nama_event VARCHAR(100) NOT NULL,
    tanggal DATE NOT NULL,
    status VARCHAR(30) NOT NULL
);

CREATE TABLE divisions (
    division_id INT AUTO_INCREMENT PRIMARY KEY,
    nama_divisi VARCHAR(100) NOT NULL,
    coordinator_id INT NULL,
    FOREIGN KEY (coordinator_id) REFERENCES users(user_id)
);

ALTER TABLE users
    ADD FOREIGN KEY (division_id) REFERENCES divisions(division_id);

CREATE TABLE tasks (
    task_id INT AUTO_INCREMENT PRIMARY KEY,
    nama VARCHAR(150) NOT NULL,
    deskripsi TEXT,
    event_id INT NOT NULL,
    division_id INT NOT NULL,
    pic_id INT NOT NULL,
    deadline DATE NOT NULL,
    prioritas VARCHAR(20) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'Belum Dimulai',
    FOREIGN KEY (event_id) REFERENCES events(event_id),
    FOREIGN KEY (division_id) REFERENCES divisions(division_id),
    FOREIGN KEY (pic_id) REFERENCES users(user_id)
);

CREATE TABLE task_checklists (
    checklist_id INT AUTO_INCREMENT PRIMARY KEY,
    task_id INT NOT NULL,
    item VARCHAR(200) NOT NULL,
    selesai TINYINT(1) NOT NULL DEFAULT 0,
    FOREIGN KEY (task_id) REFERENCES tasks(task_id)
);

CREATE TABLE task_attachments (
    attachment_id INT AUTO_INCREMENT PRIMARY KEY,
    task_id INT NOT NULL,
    nama_file VARCHAR(200) NOT NULL,
    path VARCHAR(300) NOT NULL,
    diunggah_oleh INT NOT NULL,
    diunggah_pada DATETIME NOT NULL,
    FOREIGN KEY (task_id) REFERENCES tasks(task_id),
    FOREIGN KEY (diunggah_oleh) REFERENCES users(user_id)
);

CREATE TABLE issues (
    issue_id INT AUTO_INCREMENT PRIMARY KEY,
    task_id INT NOT NULL,
    pelapor_id INT NOT NULL,
    deskripsi TEXT NOT NULL,
    urgensi VARCHAR(20) NOT NULL,
    status_eskalasi VARCHAR(30) NOT NULL DEFAULT 'Dilaporkan',
    tindak_lanjut TEXT,
    dibuat DATETIME NOT NULL,
    FOREIGN KEY (task_id) REFERENCES tasks(task_id),
    FOREIGN KEY (pelapor_id) REFERENCES users(user_id)
);

CREATE TABLE change_history (
    history_id INT AUTO_INCREMENT PRIMARY KEY,
    task_id INT NOT NULL,
    user_id INT NOT NULL,
    perubahan TEXT NOT NULL,
    waktu DATETIME NOT NULL,
    FOREIGN KEY (task_id) REFERENCES tasks(task_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE reports (
    report_id INT AUTO_INCREMENT PRIMARY KEY,
    jenis VARCHAR(30) NOT NULL,
    event_id INT NULL,
    division_id INT NULL,
    tgl_awal DATE NULL,
    tgl_akhir DATE NULL,
    format VARCHAR(5) NOT NULL,
    file_path VARCHAR(300) NOT NULL,
    dibuat_oleh INT NOT NULL,
    dibuat_pada DATETIME NOT NULL,
    FOREIGN KEY (dibuat_oleh) REFERENCES users(user_id)
);

CREATE TABLE notifications (
    notification_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    task_id INT NULL,
    tipe VARCHAR(20) NOT NULL,
    pesan VARCHAR(300) NOT NULL,
    dibaca TINYINT(1) NOT NULL DEFAULT 0,
    dibuat DATETIME NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE role_permissions (
    role VARCHAR(20) NOT NULL,
    fitur VARCHAR(50) NOT NULL,
    PRIMARY KEY (role, fitur)
);
```

### Konfigurasi koneksi

`.env.example` (tanpa password asli); setiap anggota membuat `.env` lokal dan tidak meng-commitnya:

```text
DB_HOST=localhost
DB_PORT=3306
DB_USER=planpulse_user
DB_PASSWORD=isi_password_lokal
DB_NAME=planpulse_db
```

`repositories/koneksi.py` membaca konfigurasi ini dan membuat koneksi dengan package `mariadb`.

### Contoh `requirements.txt`

```text
numpy
pandas
mariadb
fpdf2
```

Jalankan aplikasi: `python -m planpulse` (dari folder `src/`) atau perintah yang ditetapkan tim.

## 14. Konfigurasi, pengelolaan data, dan backup

- Sepakati host, port, user, nama database (tanpa password di repository), dan siapa yang boleh mengubah schema.
- `schema.sql` dan `seed.sql` adalah sumber schema bersama; setiap perubahan tabel harus memperbarui file ini dan diumumkan ke tim.
- Gunakan database lokal masing-masing dengan data dummy; backup (`mysqldump`) sebelum uji edit/hapus massal atau perubahan schema.
- Folder `attachments/` dan `data/exports/` tidak di-commit; laporan memakai nama berstempel waktu agar tidak menimpa.
- Jangan commit password, token, dump database berisi data pribadi, atau lampiran operasional.
- Untuk database bersama, koordinasikan perubahan dan jangan menghapus data anggota lain.

## 15. Keputusan yang perlu dikunci tim sebelum implementasi

Beberapa hal tidak dirinci SKPL atau menunjukkan ketidakselarasan; putuskan sebelum Sprint 1:

- [ ] **Prioritas tugas, urgensi kendala, dan tingkat/kriteria eskalasi** (FR-09 menyatakan "disepakati bersama tim").
- [ ] **Batas "mendekati deadline"** (usulan 3 hari).
- [ ] **FR-13 (persetujuan perubahan penting oleh Ketua EO):** SKPL menaruhnya di Versi 2, tetapi hasil elicitation menandai baris "Kontrol Penuh & Persetujuan" sebagai *Wajib (MVP)*. Tetapkan satu versi.
- [ ] **Akses PM pada FR-11 dan Koordinator pada FR-02/FR-09:** tabel kebutuhan hanya menyebut aktor utama, sedangkan DFD menunjukkan akses tambahan; konfirmasi matriks bagian 4.
- [ ] **Siapa membuat akun di flowmap 4.5:** gambar menyebut Ketua EO/PM, teks dan FR-12 menyebut Tim IT. Implementasi mengikuti Tim IT; revisi gambar di SKPL.
- [ ] **Mekanisme "tugas kritis":** FR-08 menggabungkan daftar tugas kritis ke satu kebutuhan; konfirmasi bahwa tidak ada kriteria "kritis" lain selain terlambat/mendekati deadline/belum selesai.
- [ ] Apakah checklist/lampiran wajib pada setiap tugas atau opsional.
- [ ] Versi Python, penggunaan `fpdf2`/`hashlib` (library di luar materi), dan algoritma sorting/searching manual vs bawaan.
- [ ] Repository GitHub, branch default, aturan review, dan maintainer.
- [ ] Pembagian module antaranggota agar konflik merge minimal.

## 16. Traceability SKPL → implementasi

### Kebutuhan fungsional

| Kebutuhan | Proses DFD | Task | Module utama | Tabel |
|---|---|---|---|---|
| FR-01 Dashboard ringkasan progres | 4.1 | PP-050, PP-051 | `services/monitoring.py` | `tasks`, `divisions` |
| FR-02 Filter & pencarian tugas | 4.2 | PP-052–054 | `monitoring.py`, `utils/search_sort.py` | `tasks` |
| FR-03 Riwayat perubahan & audit trail | 2.1, 2.2, 3.1, 3.3 | PP-043 | `services/audit.py` | `change_history` |
| FR-04 Kelola event & divisi | 2.1 | PP-030 | `services/event_divisi.py` | `events`, `divisions` |
| FR-05 Manajemen tugas & PIC | 2.2 | PP-031–033 | `services/tugas.py` | `tasks`, `task_checklists`, `task_attachments` |
| FR-06 Melihat & menerima tugas | 2.3 | PP-034 | `services/tugas.py` | `tasks` |
| FR-07 Pembaruan status tugas | 3.1 | PP-040 | `services/status_kendala.py` | `tasks`, `change_history` |
| FR-08 Deadline, pengingat, tugas kritis | 4.3, 4.4 | PP-055, PP-056 | `monitoring.py`, `notifikasi.py` | `tasks`, `notifications` |
| FR-09 Pelaporan kendala & eskalasi | 3.2, 3.3, 4.4 | PP-041, PP-042 | `services/status_kendala.py` | `issues`, `notifications` |
| FR-10 Laporan progres, kendala, tugas selesai (PDF/CSV) | 5.1, 5.2 | PP-060–062 | `services/laporan.py` | `reports` + baca `tasks`, `issues`, `events` |
| FR-11 Akses progres, bukti, riwayat | 5.3 | PP-063 | `services/laporan.py` | `task_attachments`, `change_history` |
| FR-12 Login, akun, role, hak akses | 1.1, 1.2, 1.3 | PP-020–024 | `services/auth.py`, `akun.py` | `users`, `role_permissions` |
| FR-13 s.d. FR-23 (Versi 2) | – | tidak dikerjakan | – | – |

### Kebutuhan non-fungsional MVP

| NFR | Penanganan | Task |
|---|---|---|
| NFR-PE-01 Respons dashboard ≤ 2 detik | Diadaptasi: uji 5.000 tugas (deviasi) | PP-070 |
| NFR-PE-02 Ketersediaan & respons sistem | Fitur utama ≤ 2 detik | PP-070 |
| NFR-US-01 Kemudahan di lapangan (<15 menit) | Menu sederhana, uji orientasi | PP-071 |
| NFR-US-02 Kemudahan update tugas | Alur update status ≤ 3 langkah | PP-071 |
| NFR-O-01 Respons seketika | Pesan `[OK]/[GAGAL]` seragam | PP-071 |
| NFR-SE-01 Keamanan data | Login, hash+salt, otorisasi role | PP-020–024 |
| NFR-SE-02 Pembatasan hak akses Admin | Admin baca saja | PP-024, PP-063 |
| NFR-PO-01 Multi-device | Diadaptasi: multi-OS (deviasi) | PP-070 |
| NFR-MA-01 Kemudahan pemeliharaan | Tiga lapisan, modul per proses, dokumentasi | PP-001, PP-074 |

## 17. Referensi sumber

Rencana ini disusun langsung dari dokumen **SKPL Sistem Monitoring Event Task — PlanPulse**:

- Bab 1–3: tujuan, ruang lingkup, stakeholder, aktor, FR-01–FR-12, dan 9 NFR MVP.
- Bab 4: flowmap 4.1–4.5.
- Bab 5: konteks, DFD level 1 dan 2, penyimpanan data, dan kamus data.
- Bab 6–8: Agile Scrum, tiga sprint, jadwal empat minggu, dan anggaran.
- Bab 9: arsitektur Modular Monolith 3-Tier dan desain database 3NF.

Hal yang diubah dari SKPL hanya media antarmuka (web → CLI) beserta konsekuensinya (bagian 2). Fitur Versi 2 tetap berstatus Optional dan di luar implementasi ini.

## 18. Panduan kolaborasi untuk anggota tim

Bagian ini adalah panduan kerja Git untuk anggota yang baru bergabung. Panduan ini **tidak menambah atau mengubah task fitur PlanPulse**; tujuannya menyamakan cara setiap anggota mengambil kode, mengerjakan task, dan mengirim perubahan.

### 18.1. Persiapan sebelum clone

Pastikan perangkat sudah memiliki:

- Git.
- Python sesuai versi yang ditetapkan tim (disarankan Python 3.10+).
- Editor kode, misalnya VS Code.
- Akses ke repository **GitHub** tim, termasuk izin untuk clone, push branch, dan membuat Pull Request. Jika repository privat, pengelola harus mengundang akun GitHub anggota.

Periksa instalasi:

```bash
git --version
python --version
```

Jika perintah `python` tidak dikenali di Windows, coba `py --version`. Gunakan satu versi Python yang sama dengan anggota lain.

Atur identitas Git satu kali pada perangkat masing-masing. Gunakan nama dan email yang sesuai dengan akun Git hosting:

```bash
git config --global user.name "Nama Anggota"
git config --global user.email "email-akun-git@example.com"
```

Autentikasi ke layanan Git menggunakan SSH key atau metode HTTPS/token yang disediakan Git hosting. Jangan menaruh token/password di URL remote, file source code, atau README.

### 18.2. Clone repository

Minta URL clone dari pengelola repository, lalu jalankan:

```bash
git clone <repository-url>
cd <nama-folder-repository>
```

Contoh format URL (bukan URL repository PlanPulse yang sebenarnya):

```bash
git clone https://github.com/<organisasi>/<repository>.git
```

Periksa remote dan branch yang tersedia:

```bash
git remote -v
git branch -a
```

Jika tim menggunakan branch integrasi `develop`, pastikan branch tersebut tersedia. Jika tim memutuskan tidak menggunakan `develop`, gunakan `main` sebagai branch dasar sesuai kesepakatan pengelola repository. Jangan membuat branch dasar baru tanpa koordinasi. Pengelola repository dapat mengaktifkan branch protection agar perubahan ke branch utama masuk melalui Pull Request.

### 18.3. Setup environment lokal

Buat virtual environment dan install library yang dipakai proyek:

```bash
# Buat virtual environment
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1

# Linux/macOS
source .venv/bin/activate

# Install dependency
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Jika `requirements.txt` belum tersedia, install sementara dengan:

```bash
python -m pip install numpy pandas mariadb
```

Pastikan folder `data/` dan file CSV contoh tersedia. Gunakan data dummy dan jangan menimpa dataset bersama tanpa koordinasi. Setiap anggota juga perlu menyiapkan MariaDB lokal atau memperoleh akses ke database pengembangan tim. Jangan mengunggah file `.env` atau password database ke GitHub.

Verifikasi library:

```bash
python -c "import numpy, pandas; print('NumPy dan pandas siap')"
```

Jalankan program sesuai entry point yang tersedia, misalnya `python -m planpulse` jika package berada di root repository. Jika memakai folder `src/`, ikuti perintah yang disepakati pada bagian Setup developer.

Jika entry point module belum selesai, jalankan file utama sesuai instruksi task yang sedang dikerjakan.

### 18.4. Ambil perubahan terbaru sebelum mulai task

Sebelum membuat branch baru, pindah ke branch dasar tim dan tarik perubahan terbaru. Contoh jika tim memakai `develop`:

```bash
git switch develop
git pull origin develop
```

Jika tim tidak memakai `develop`, lakukan pada `main`:

```bash
git switch main
git pull origin main
```

Jangan mulai task dari branch lokal yang sudah tertinggal jauh. Jika branch dasar belum ada secara lokal, gunakan `git fetch origin` lalu `git switch --track origin/develop` (atau `origin/main`, sesuai kebijakan tim).

### 18.5. Buat branch untuk task sendiri

Satu branch sebaiknya mengerjakan satu issue/task agar review mudah. Gunakan pola nama branch yang disepakati pada bagian Strategi Git:

```bash
# Contoh task fitur
git switch -c feature/PP-021-search-tasks

# Contoh perbaikan bug
git switch -c fix/PP-032-status-validation

# Contoh dokumentasi
git switch -c docs/PP-052-contributor-guide
```

Ganti nomor dan deskripsi dengan ID task yang benar. Jangan mengerjakan langsung di `main` atau `develop`. Sebelum mengubah file, pastikan branch aktif sudah benar:

```bash
git branch --show-current
git status
```

### 18.6. Selama mengerjakan task

- Baca deskripsi issue, dependency, dan acceptance criteria sebelum coding.
- Batasi perubahan pada ruang lingkup task. Jika menemukan pekerjaan lain, buat/catat issue terpisah.
- Ikuti struktur folder, pembagian module, schema MariaDB, format CSV ekspor, dan aturan penamaan pada README.
- Tambahkan atau perbarui test yang relevan.
- Jika mengubah schema tabel atau format CSV, koordinasikan dengan anggota lain karena module berbeda dapat bergantung pada struktur yang sama.
- Jangan commit `.env`, password, token, dump database, file lampiran operasional, cache, virtual environment, atau data pribadi.
- Periksa perubahan sebelum commit:

```bash
git status
git diff
git diff --check
```

Jalankan test yang relevan sebelum mengirim perubahan. Untuk test bawaan `unittest`, perintah umumnya:

```bash
python -m unittest discover -s tests -v
```

Jika struktur test belum tersedia atau belum lengkap, jalankan test yang sudah ada dan tuliskan keterbatasannya pada deskripsi PR.

### 18.7. Stage dan commit

Pilih file yang memang menjadi bagian task. Hindari `git add .` secara otomatis sebelum memeriksa status, karena file konfigurasi lokal atau data sementara bisa ikut ter-stage.

```bash
# Stage file tertentu
git add src/planpulse/utils/search_sort.py tests/test_search.py

# Periksa apa yang akan di-commit
git status
git diff --cached

# Commit dengan Conventional Commits
git commit -m "feat(search): implement task search for PP-021"
```

Contoh prefix commit:

| Prefix | Kapan digunakan |
|---|---|
| `feat` | Menambah kemampuan/fungsi |
| `fix` | Memperbaiki bug |
| `test` | Menambah atau memperbaiki test |
| `docs` | Mengubah dokumentasi |
| `refactor` | Merapikan struktur tanpa mengubah perilaku |
| `chore` | Pekerjaan pemeliharaan umum |
| `build` | Konfigurasi build/dependency |

Buat commit yang kecil dan fokus. Jika satu task memiliki perubahan dokumentasi dan implementasi yang terpisah secara logis, keduanya boleh dibuat sebagai commit terpisah. Jangan memasukkan perubahan yang tidak berkaitan hanya karena sudah ada di working directory.

### 18.8. Push branch ke remote

Kirim branch ke repository bersama:

```bash
git push -u origin feature/PP-021-search-tasks
```

Untuk push berikutnya pada branch yang sama cukup:

```bash
git push
```

Push branch milik sendiri, bukan langsung ke `main`/`develop`. Jika push ditolak karena branch remote memiliki commit baru, jangan langsung memakai `--force`; ambil perubahan remote dan selesaikan integrasi dengan cara yang disepakati tim.

### 18.9. Buat Pull Request / Merge Request

Setelah push, buka halaman repository di Git hosting dan buat **Pull Request (PR) di GitHub**:

- **Source/compare:** branch task milik sendiri.
- **Target/base:** `develop` jika tim menggunakan branch integrasi; jika tidak, `main`.
- Cantumkan ID issue/task, misalnya `PP-020`.
- Jelaskan tujuan, perubahan utama, cara menguji, hasil test, perubahan schema database/format CSV/konfigurasi, dan risiko yang diketahui.
- Lampirkan screenshot/output terminal bila membantu reviewer.
- Minta review dari anggota yang ditunjuk.
- Tanggapi komentar reviewer dengan commit tambahan pada branch yang sama.
- Merge hanya setelah approval dan pemeriksaan yang diwajibkan tim terpenuhi.

Template deskripsi PR yang dapat disalin:

```markdown
## Ringkasan
- Apa yang diubah?

## Task terkait
- PP-XXX

## Cara pengujian
1. ...
2. ...

## Hasil test
- [ ] Test lulus
- [ ] Test belum tersedia (jelaskan alasannya)

## Dampak lain
- Format file CSV:
- Konfigurasi:
- Risiko/catatan:
```

### 18.10. Sinkronkan branch saat task masih dikerjakan

Jika branch dasar berubah ketika task sedang dikerjakan, ambil perubahan terbaru. Pilih satu cara integrasi sesuai kebijakan tim; jangan mencampur merge dan rebase tanpa memahami dampaknya.

Opsi merge (lebih mudah dipahami untuk anggota baru):

```bash
git fetch origin
git switch feature/PP-021-search-tasks
git merge origin/develop
```

Ganti `origin/develop` dengan `origin/main` jika tim tidak menggunakan `develop`. Selesaikan konflik jika ada, jalankan test lagi, lalu push branch.

Opsi rebase hanya jika tim menyepakatinya dan branch belum dipakai bersama:

```bash
git fetch origin
git switch feature/PP-021-search-tasks
git rebase origin/develop
```

Setelah rebase pada branch yang sudah pernah di-push, koordinasikan dengan tim sebelum memperbarui remote. Jangan menggunakan `git push --force` pada branch bersama; bila benar-benar diperlukan, gunakan `--force-with-lease` hanya atas persetujuan tim.

### 18.11. Menangani merge conflict

Jika Git memberi tahu ada conflict:

1. Baca file yang konflik dan identifikasi bagian yang berubah pada kedua branch.
2. Buka file, cari penanda `<<<<<<<`, `=======`, dan `>>>>>>>`.
3. Gabungkan isi yang benar secara manual; jangan sekadar menghapus penanda tanpa memahami perubahan.
4. Hapus seluruh penanda conflict dan pastikan kode/dokumentasi tetap utuh.
5. Tandai file selesai dan jalankan test:

```bash
git status
git add <file-yang-sudah-diperbaiki>
```

Untuk merge:

```bash
git commit
```

Untuk rebase:

```bash
git rebase --continue
```

Jika tidak yakin, batalkan operasi sebelum mengambil keputusan:

```bash
# Batalkan merge yang sedang berlangsung
git merge --abort

# Atau batalkan rebase yang sedang berlangsung
git rebase --abort
```

Minta bantuan pemilik file/anggota terkait jika conflict menyangkut format CSV, aturan data, alur menu, atau perubahan yang saling bertentangan. Jangan memilih salah satu versi secara membabi buta.

### 18.12. Setelah PR di-merge

Perbarui branch dasar lokal sebelum memulai task berikutnya:

```bash
git switch develop
git pull origin develop
```

Jika tim tidak menggunakan `develop`, gunakan `main`. Hapus branch task lokal setelah yakin PR sudah ter-merge dan tidak diperlukan lagi:

```bash
git branch -d feature/PP-021-search-tasks
```

Branch remote dapat dihapus melalui Git hosting atau dengan perintah berikut jika kebijakan tim mengizinkan:

```bash
git push origin --delete feature/PP-021-search-tasks
```

Kemudian buat branch baru untuk task berikutnya dari branch dasar yang sudah diperbarui.

### 18.13. Checklist singkat anggota sebelum mengirim PR

- [ ] Saya mengerjakan task pada branch sendiri, bukan `main`/`develop`.
- [ ] Branch dibuat dari branch dasar terbaru.
- [ ] Perubahan hanya mencakup scope task terkait.
- [ ] Tidak ada `.env`, credential, dump DB, lampiran, atau data pribadi yang ikut ter-stage.
- [ ] Test relevan sudah dijalankan; hasil/keterbatasannya dicatat.
- [ ] `git diff --check` tidak menunjukkan whitespace error.
- [ ] Commit message mengikuti Conventional Commits dan mencantumkan ID task bila relevan.
- [ ] Branch sudah di-push dan PR/MR dibuat ke target yang benar.
- [ ] Deskripsi PR menjelaskan perubahan dan cara pengujian.

**Catatan kebijakan tim:** pengelola repository perlu menetapkan URL clone, branch target PR (`develop` atau `main`), aturan jumlah approval, perlindungan branch, dan apakah merge menggunakan merge commit, squash, atau rebase. README ini menjelaskan alur umum; keputusan tersebut harus mengikuti konfigurasi repository yang benar-benar digunakan tim.
