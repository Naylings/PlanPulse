# PlanPulse — Event & Task Monitoring (CLI)

> Sistem monitoring progres SOP/tugas Event Organizer (EO) berbasis **Python CLI + MariaDB**.

Dokumen ini adalah rencana implementasi teknis yang diturunkan dari SKPL *Sistem Monitoring Event/Task — PlanPulse*. Implementasi dibatasi pada aplikasi terminal; bukan aplikasi web.

## 1. Ringkasan proyek

PlanPulse memusatkan pencatatan event, divisi, tugas SOP, PIC, deadline, status, kendala, riwayat perubahan, dan laporan agar Project Manager/ketua EO dapat memantau pekerjaan lintas divisi.

### Sasaran MVP

- Memiliki akun individual dan hak akses berdasarkan role.
- Mengelola event, divisi, koordinator, tugas SOP, PIC, deadline, prioritas, checklist, dan lampiran.
- Memungkinkan PIC memperbarui status dan melaporkan kendala.
- Menampilkan progres, tugas kritis/terlambat, filter, dan pencarian dari CLI.
- Menyimpan audit trail perubahan data.
- Menghasilkan laporan progres/kendala/tugas selesai dalam CSV; dukungan PDF menjadi task terpisah sesuai ketersediaan dependensi.
- Menyediakan akses baca untuk Admin/Dokumentasi sesuai kewenangan.

### Di luar MVP

Fitur Versi 2 tidak dikerjakan pada fase ini: approval perubahan penting, komentar/mention, portal client, dashboard multi-event owner khusus, guest link vendor, notifikasi email otomatis, informasi publik audience, serta akses sponsor/media partner/venue.

## 2. Batasan teknologi

| Area | Keputusan |
|---|---|
| Bahasa | Python 3.11+ (versi final dikunci di `pyproject.toml`/dokumentasi) |
| Antarmuka | CLI / terminal interaktif |
| Database | MySQL atau MariaDB, mengikuti database server yang digunakan melalui XAMPP/Laragon |
| Database environment | XAMPP atau Laragon |
| Driver database | Disesuaikan dengan jenis database server yang digunakan |
| SQL | SQL langsung dengan parameter binding; tanpa ORM |
| CLI entry point | `python -m planpulse` |
| Testing | `unittest` bawaan Python |
| Version control | Git |
| Export wajib | CSV melalui standard library |
| Export PDF | Opsional; evaluasi `reportlab` bila dependency tambahan diizinkan |
| File lampiran | File lokal di direktori data aplikasi; path dan metadata disimpan di MariaDB |

**Tidak digunakan:** Django, Flask, FastAPI, frontend HTML/CSS/JavaScript, SPA, REST API, SQLAlchemy/ORM, microservices, cloud storage, atau layanan email pada MVP.

### Catatan adaptasi dari SKPL

SKPL awal menyebut sistem web, browser multi-device, presentation layer web, dan REST API. Karena batasan implementasi sekarang adalah CLI, bagian tersebut tidak diimplementasikan secara literal. Alur dan kebutuhan bisnis MVP dipertahankan melalui menu/perintah terminal. NFR multi-device/browser dan UX web perlu ditandai sebagai *tidak berlaku pada bentuk CLI*, bukan diklaim telah terpenuhi. NFR waktu respons tetap diuji pada operasi CLI/database dalam lingkungan uji yang disepakati.

## 3. Arsitektur aplikasi

Gunakan **modular monolith** dengan pemisahan tanggung jawab berlapis. Semua modul berjalan dalam satu proses Python dan satu database MariaDB.

```text
User
 |
 v
CLI / Presentation
  - menu, input, validasi format, output tabel
 |
 v
Application / Use Cases
  - autentikasi, otorisasi, workflow event/tugas/kendala
 |
 v
Domain
  - aturan status, deadline, progres, permission
 |
 v
Repository / Data Access
  - SQL terparameterisasi, transaksi, mapping row
 |
 v
MariaDB
```

### Struktur direktori yang dituju

```text
planpulse/
├── README.md
├── pyproject.toml
├── .env.example
├── .gitignore
├── migrations/
│   ├── 001_create_core_tables.sql
│   ├── 002_create_task_tracking_tables.sql
│   └── 003_add_indexes_and_constraints.sql
├── scripts/
│   ├── create_admin.py
│   └── seed_demo.py
├── src/
│   └── planpulse/
│       ├── __init__.py
│       ├── __main__.py
│       ├── cli/
│       │   ├── app.py
│       │   ├── menus.py
│       │   ├── prompts.py
│       │   └── formatters.py
│       ├── config/
│       │   └── settings.py
│       ├── domain/
│       │   ├── enums.py
│       │   ├── permissions.py
│       │   └── rules.py
│       ├── services/
│       │   ├── auth_service.py
│       │   ├── user_service.py
│       │   ├── event_service.py
│       │   ├── division_service.py
│       │   ├── task_service.py
│       │   ├── issue_service.py
│       │   ├── dashboard_service.py
│       │   └── report_service.py
│       ├── repositories/
│       │   ├── base.py
│       │   ├── user_repository.py
│       │   ├── event_repository.py
│       │   ├── task_repository.py
│       │   └── report_repository.py
│       └── infrastructure/
│           ├── database.py
│           ├── password_hasher.py
│           ├── file_storage.py
│           └── csv_exporter.py
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
└── data/
    └── attachments/             # jangan commit file operasional
```

Direktori dapat disederhanakan selama pemisahan CLI, aturan bisnis, SQL, dan infrastruktur tetap jelas.

### Aturan dependensi

1. CLI hanya memanggil service/use case; CLI tidak menjalankan SQL.
2. Service memvalidasi aturan bisnis dan permission sebelum mengubah data.
3. Repository menjadi satu-satunya tempat query SQL.
4. Query memakai placeholder/parameter binding, tidak menggabungkan input pengguna ke SQL.
5. Perubahan multi-tabel memakai transaksi dan rollback ketika gagal.
6. Audit log ditulis dalam transaksi yang sama dengan perubahan yang diaudit.
7. Waktu disimpan konsisten (disarankan UTC di database); tampilan CLI mengikuti timezone operasional yang disepakati.
8. Error database ditangkap dan diterjemahkan menjadi pesan CLI yang aman; jangan tampilkan password, token, atau connection string.

## 4. Role dan matriks akses MVP

Role yang digunakan:

- `IT_ADMIN`: membuat/menonaktifkan akun, menetapkan role, membantu pemeliharaan.
- `PROJECT_MANAGER`: kontrol event dan seluruh tugas pada event yang dikelolanya.
- `DIVISION_COORDINATOR`: mengelola divisi dan tugas pada divisinya; menindaklanjuti kendala.
- `PIC`: melihat tugas yang ditugaskan kepadanya, memperbarui status, checklist, dan melaporkan kendala.
- `DOCUMENTATION`: membaca progres, riwayat, dan bukti/lampiran; tidak mengubah tugas.

| Aksi | IT Admin | PM | Koordinator | PIC | Dokumentasi |
|---|---:|---:|---:|---:|---:|
| Kelola akun/role | Ya | Tidak | Tidak | Tidak | Tidak |
| Kelola event | Ya* | Ya | Tidak | Tidak | Tidak |
| Kelola divisi | Ya* | Ya | Divisi sendiri* | Tidak | Tidak |
| Buat/edit tugas | Ya* | Ya | Divisi sendiri | Tidak | Tidak |
| Lihat tugas | Ya* | Semua event terkait | Divisi sendiri | Tugas sendiri | Baca sesuai scope |
| Ubah status/checklist | Tidak* | Ya | Ya | Tugas sendiri | Tidak |
| Laporkan kendala | Tidak* | Ya | Ya | Tugas sendiri | Tidak |
| Tindak lanjut/eskalasi | Tidak* | Ya | Divisi sendiri | Tidak | Tidak |
| Lihat audit trail | Ya | Event terkait | Divisi sendiri | Riwayat tugas sendiri (bila diizinkan) | Baca sesuai scope |
| Ekspor laporan | Ya* | Ya | Scope divisi | Tidak | Ya, baca saja |

`*` Detail final harus disepakati tim. Hak akses ditegakkan di service layer, bukan hanya dengan menyembunyikan menu. Default adalah *deny*.

## 5. Model data MariaDB

Rancangan berikut merupakan baseline implementasi yang mengikuti kamus data SKPL dan menormalkan data hingga mendekati 3NF. Finalisasi nama kolom/relasi dilakukan pada migration pertama.

### Tabel inti

| Tabel | Kolom penting | Tujuan |
|---|---|---|
| `roles` | `id`, `code`, `name` | Master role |
| `users` | `id`, `role_id`, `division_id` nullable, `name`, `email`, `password_hash`, `is_active`, timestamps | Akun individual |
| `events` | `id`, `name`, `start_date`, `end_date` nullable, `status`, timestamps | Event |
| `divisions` | `id`, `event_id`, `name`, `coordinator_user_id` nullable | Divisi per event |
| `tasks` | `id`, `event_id`, `division_id`, `pic_user_id` nullable, `title`, `description`, `deadline`, `priority`, `status`, timestamps | Tugas SOP |
| `task_checklist_items` | `id`, `task_id`, `label`, `is_done`, `position`, timestamps | Checklist tugas |
| `task_attachments` | `id`, `task_id`, `uploaded_by`, `original_name`, `storage_path`, `mime_type`, `size_bytes`, `created_at` | Metadata lampiran |
| `issues` | `id`, `task_id`, `reported_by`, `description`, `urgency`, `status`, `escalated_to`, timestamps | Kendala dan eskalasi |
| `issue_updates` | `id`, `issue_id`, `actor_user_id`, `note`, `old_status`, `new_status`, `created_at` | Tindak lanjut kendala |
| `audit_logs` | `id`, `actor_user_id`, `entity_type`, `entity_id`, `action`, `old_value`, `new_value`, `created_at` | Jejak perubahan |
| `notifications` | `id`, `user_id`, `type`, `message`, `related_entity_type`, `related_entity_id`, `is_read`, `created_at` | Notifikasi internal CLI |

Laporan MVP dapat dibuat *on demand* dari query; tabel `reports` tidak wajib kecuali tim memerlukan arsip metadata ekspor. Lampiran fisik disimpan di filesystem lokal, bukan BLOB database. Jangan menyimpan password plaintext.

### Relasi utama

```text
roles 1 ─── * users
events 1 ─── * divisions
events 1 ─── * tasks
divisions 1 ─── * tasks
users 1 ─── * tasks              (sebagai PIC)
tasks 1 ─── * task_checklist_items
tasks 1 ─── * task_attachments
tasks 1 ─── * issues
issues 1 ─── * issue_updates
users 1 ─── * audit_logs
users 1 ─── * notifications
```

### Aturan database

- Gunakan InnoDB, foreign key, index pada foreign key dan kolom filter.
- Email pengguna harus unik; normalisasi email sebelum menyimpan.
- `status` tugas: `NOT_STARTED`, `IN_PROGRESS`, `COMPLETED`, `ON_HOLD`.
- `priority`: `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`.
- `urgency` kendala dan status eskalasi memakai daftar nilai yang disepakati dan divalidasi service.
- Deadline boleh `NULL` hanya jika aturan bisnis mengizinkan; keputusan ini harus ditetapkan sebelum migration.
- Hindari hard delete untuk data historis; gunakan status aktif/arsip atau soft delete bila diperlukan.
- Index minimum: `tasks(event_id, status)`, `tasks(division_id, status)`, `tasks(pic_user_id, status)`, `tasks(deadline, status)`, `issues(task_id, status)`, `audit_logs(entity_type, entity_id, created_at)`.
- Gunakan `DECIMAL` hanya bila ada nilai numerik finansial; fitur keuangan sendiri berada di luar lingkup.

## 6. Alur penggunaan CLI

Contoh menu setelah login:

```text
PlanPulse — Event & Task Monitoring
User: naya | Role: PROJECT_MANAGER

1. Dashboard
2. Kelola Event
3. Kelola Divisi
4. Kelola Tugas SOP
5. Tugas Saya
6. Kendala & Eskalasi
7. Notifikasi
8. Laporan
9. Audit Trail
0. Logout
Pilih menu:
```

Contoh alur PIC:

```text
Tugas Saya
1. Lihat daftar tugas
2. Detail tugas
3. Update status
4. Update checklist
5. Laporkan kendala
0. Kembali
```

Perintah CLI wajib memberi konfirmasi untuk aksi destruktif, validasi input, dan pesan berhasil/gagal yang jelas. Jangan mengandalkan menu sebagai kontrol keamanan.

## 7. Backlog implementasi — task terperinci

Task di bawah diurutkan sebagai dependency. Setiap task sebaiknya menjadi issue GitHub tersendiri dengan checklist, owner, dan acceptance criteria.

### EPIC 0 — Repository, tooling, dan baseline

- [x] **PP-001 — Inisialisasi repository Python**
  - Buat struktur `src/planpulse`, `tests`, `migrations`, `scripts`, `data/attachments`.
  - Tambahkan `__init__.py`, `__main__.py`, dan entry point `python -m planpulse`.
  - Acceptance: modul dapat dijalankan dan menampilkan pesan CLI awal.
- [x] **PP-002 — Konfigurasi proyek**
  - Tambahkan konfigurasi Python, versi minimum, dependency driver MariaDB, dan instruksi instalasi.
  - Buat `.env.example`; jangan commit `.env`.
  - Acceptance: aplikasi membaca konfigurasi tanpa hardcode credential.
- [x] **PP-003 — Git hygiene**
  - Buat `.gitignore` untuk virtualenv, cache Python, `.env`, log, hasil export, database dump, dan lampiran operasional.
  - Tambahkan template issue/PR bila menggunakan GitHub.
  - Acceptance: file rahasia dan artefak lokal tidak masuk `git status`.
- [x] **PP-004 — Logging dan error handling dasar**
  - Konfigurasi logging ke terminal/file tanpa credential.
  - Definisikan error domain seperti `ValidationError`, `PermissionDenied`, `NotFound`, dan `DatabaseUnavailable`.
  - Acceptance: error yang dikenal menghasilkan pesan singkat dan tidak membocorkan traceback kepada pengguna.

### EPIC 1 — Database dan fondasi data

- [x] **PP-010 — Setup database lokal melalui XAMPP/Laragon**
  - Gunakan database MySQL/MariaDB yang tersedia melalui XAMPP atau Laragon.
  - Dokumentasikan cara menjalankan database server.
  - Buat database khusus PlanPulse dengan charset `utf8mb4`.
  - Buat user aplikasi khusus dengan privilege minimum.
  - Catat konfigurasi host, port, nama database, dan credential
    pada file `.env`.
  - Jangan menggunakan akun administrator/root sebagai akun aplikasi.
  Acceptance:
    - Database server berjalan melalui XAMPP/Laragon.
    - Database PlanPulse berhasil dibuat.
    - Aplikasi dapat terhubung menggunakan akun non-root.
- [ ] **PP-011 — Database connection manager**
  - Implementasikan koneksi menggunakan MariaDB Connector/Python.
  - Tambahkan context manager untuk koneksi/cursor dan pengelolaan transaksi.
  - Acceptance: koneksi ditutup pada jalur sukses maupun exception.
- [ ] **PP-012 — Migration runner sederhana**
  - Buat tabel `schema_migrations` dan runner SQL berurutan.
  - Migration harus idempotent secara operasional: migration yang sudah tercatat tidak dijalankan ulang.
  - Acceptance: database kosong dapat dibuat dari seluruh migration.
- [ ] **PP-013 — Migration master data**
  - Buat `roles`, `users`, `events`, `divisions`.
  - Tambahkan PK, FK, unique constraint, timestamps, dan index.
  - Acceptance: relasi valid dan constraint menolak data orphan/duplikat.
- [ ] **PP-014 — Migration task tracking**
  - Buat `tasks`, `task_checklist_items`, `task_attachments`.
  - Acceptance: tugas terhubung ke event/divisi dan dapat memiliki PIC/checklist/lampiran.
- [ ] **PP-015 — Migration issue, audit, notification**
  - Buat `issues`, `issue_updates`, `audit_logs`, `notifications`.
  - Acceptance: seluruh tabel mempunyai FK/index yang sesuai dan mendukung histori.
- [ ] **PP-016 — Seed role dan data demo**
  - Seed role baku dan data event/divisi/tugas demo yang tidak memakai data personal nyata.
  - Acceptance: seed dapat dijalankan di database development dan tidak menggandakan record saat diulang.

### EPIC 2 — Authentication dan authorization (FR-12)

- [ ] **PP-020 — Password hashing**
  - Simpan hash password dengan algoritma password hashing yang sesuai; gunakan PBKDF2-HMAC dari standard library dengan salt acak dan parameter yang dapat ditingkatkan, atau library password-hashing khusus jika disetujui.
  - Jangan pernah log password.
  - Acceptance: password benar dapat diverifikasi, password salah ditolak, hash berbeda untuk password yang sama karena salt.
- [ ] **PP-021 — Login/logout**
  - Prompt email dan password; gunakan `getpass` untuk input password.
  - Buat session pengguna dalam memori proses; logout menghapus session.
  - Acceptance: menu terlindungi tidak dapat diakses sebelum login.
- [ ] **PP-022 — Role permission policy**
  - Implementasikan permission matrix di `domain/permissions.py`.
  - Cek akses pada setiap service/use case.
  - Acceptance: akses ditolak walaupun pengguna memanggil service tanpa melalui menu.
- [ ] **PP-023 — Kelola akun**
  - IT Admin dapat membuat, mengubah role, mengaktifkan/menonaktifkan akun, dan melakukan reset password sesuai kebijakan.
  - Acceptance: email unik dan akun nonaktif tidak dapat login.
- [ ] **PP-024 — Scope data per role**
  - Terapkan pembatasan PM/event, koordinator/divisi, PIC/tugas milik sendiri, dan dokumentasi/read-only.
  - Acceptance: uji lintas divisi/event tidak mengembalikan data yang tidak berhak dilihat.

### EPIC 3 — Event dan divisi (FR-04)

- [ ] **PP-030 — CRUD event**
  - Buat, lihat, ubah, arsipkan event; validasi nama, tanggal, dan status.
  - Acceptance: event terarsip tidak menerima tugas baru kecuali kebijakan mengizinkan.
- [ ] **PP-031 — CRUD divisi**
  - Buat divisi di dalam event dan tetapkan koordinator.
  - Acceptance: divisi harus terkait event yang valid; koordinator harus user aktif dengan role yang sesuai.
- [ ] **PP-032 — Daftar dan detail event/divisi**
  - Tampilkan ringkasan event, divisi, koordinator, jumlah tugas, dan progres.
  - Acceptance: daftar mengikuti scope akses pengguna.

### EPIC 4 — Manajemen tugas SOP dan PIC (FR-05, FR-06)

- [ ] **PP-040 — CRUD tugas**
  - Buat/edit/detail/arsipkan tugas dengan judul, deskripsi, event, divisi, deadline, prioritas.
  - Acceptance: validasi referensi event/divisi dan aturan tanggal.
- [ ] **PP-041 — Penetapan PIC**
  - Tetapkan PIC pada tugas; pastikan PIC aktif dan berada dalam scope divisi/event.
  - Acceptance: PIC dapat melihat tugas yang ditugaskan kepadanya.
- [ ] **PP-042 — Checklist tugas**
  - Tambah, ubah, urutkan, dan tandai checklist selesai.
  - Acceptance: perubahan checklist tersimpan dan tercatat di audit log.
- [ ] **PP-043 — Lampiran file**
  - Salin file ke `data/attachments` dengan nama internal unik; simpan metadata dan path.
  - Validasi ukuran/ekstensi yang diizinkan; cegah path traversal.
  - Acceptance: lampiran hanya dapat diakses role yang berhak; file tidak ikut Git.
- [ ] **PP-044 — Daftar tugas PIC**
  - Tampilkan tugas milik PIC dengan status, prioritas, deadline, event, dan divisi.
  - Acceptance: PIC tidak melihat tugas milik PIC lain kecuali permission mengizinkan.

### EPIC 5 — Status, kendala, deadline, notifikasi (FR-07, FR-08, FR-09)

- [ ] **PP-050 — Workflow status tugas**
  - Implementasikan status `NOT_STARTED`, `IN_PROGRESS`, `COMPLETED`, `ON_HOLD`.
  - Validasi transisi status dan hak pengguna.
  - Acceptance: status invalid ditolak dan setiap perubahan menghasilkan audit record.
- [ ] **PP-051 — Laporan kendala**
  - PIC/Koordinator mencatat deskripsi, urgensi, tugas terkait, dan waktu pelaporan.
  - Acceptance: kendala tersimpan dan dapat dilihat koordinator yang berwenang.
- [ ] **PP-052 — Tindak lanjut dan eskalasi**
  - Koordinator/PM menambah tindak lanjut, penerima eskalasi, dan status eskalasi.
  - Acceptance: histori tindak lanjut tidak menimpa catatan sebelumnya.
- [ ] **PP-053 — Deadline evaluator**
  - Hitung tugas mendekati deadline dan terlambat berdasarkan waktu saat ini dan status belum selesai.
  - Tetapkan ambang “mendekati deadline” melalui konfigurasi.
  - Acceptance: tugas selesai tidak muncul sebagai terlambat; batas waktu diuji pada timezone yang disepakati.
- [ ] **PP-054 — Notifikasi dalam aplikasi**
  - Buat notifikasi CLI untuk deadline, kendala baru, dan eskalasi.
  - Sediakan daftar notifikasi dan tandai telah dibaca.
  - Acceptance: notifikasi hanya terlihat oleh penerima yang berhak; tidak mengirim email pada MVP.

### EPIC 6 — Audit trail (FR-03)

- [ ] **PP-060 — Audit service**
  - Catat actor, entitas, ID entitas, aksi, nilai lama/baru, timestamp.
  - Redaksi password/hash, credential, dan data sensitif dari payload audit.
  - Acceptance: operasi gagal tidak meninggalkan audit record palsu.
- [ ] **PP-061 — Integrasi audit ke use case**
  - Hubungkan audit dengan perubahan akun, event, divisi, tugas, status, checklist, dan kendala.
  - Tulis audit dalam transaksi yang sama.
  - Acceptance: rollback perubahan juga rollback audit.
- [ ] **PP-062 — Tampilan riwayat**
  - Filter histori berdasarkan event, tugas, actor, jenis aksi, dan periode.
  - Acceptance: Dokumentasi dapat membaca histori sesuai scope, tanpa kemampuan mengubahnya.

### EPIC 7 — Dashboard dan pencarian (FR-01, FR-02)

- [ ] **PP-070 — Perhitungan progres**
  - Definisikan rumus progres: jumlah tugas `COMPLETED` dibagi total tugas dalam scope × 100.
  - Tetapkan perilaku ketika belum ada tugas (tampilkan 0% atau N/A secara konsisten).
  - Acceptance: hasil agregasi cocok dengan data uji.
- [ ] **PP-071 — Dashboard keseluruhan**
  - Tampilkan jumlah tugas per status, persentase progres, tugas kritis, dan tugas terlambat.
  - Acceptance: agregasi hanya menggunakan data yang dapat diakses role.
- [ ] **PP-072 — Dashboard per divisi**
  - Tampilkan progres dan ringkasan kendala per divisi.
  - Acceptance: PM melihat scope event; koordinator hanya divisinya.
- [ ] **PP-073 — Filter dan pencarian**
  - Filter event/divisi/PIC/status/deadline dan pencarian kata kunci.
  - Acceptance: filter dapat dikombinasikan dan query memakai parameter binding.

### EPIC 8 — Pelaporan dan dokumentasi (FR-10, FR-11)

- [ ] **PP-080 — Query laporan**
  - Susun laporan progres, kendala, dan tugas selesai berdasarkan event/divisi/periode.
  - Acceptance: total laporan konsisten dengan dashboard dan filter.
- [ ] **PP-081 — Export CSV**
  - Ekspor menggunakan modul `csv` standard library; gunakan UTF-8 dan header kolom yang jelas.
  - Acceptance: CSV dapat dibuka di spreadsheet dan tidak memasukkan data di luar permission.
- [ ] **PP-082 — Evaluasi export PDF**
  - Tentukan apakah dependency `reportlab` diizinkan dalam batasan proyek.
  - Jika disetujui, buat PDF sederhana; jika tidak, dokumentasikan CSV sebagai format yang tersedia pada build CLI.
  - Acceptance: keputusan dan keterbatasan tertulis; jangan mengklaim PDF tersedia sebelum diuji.
- [ ] **PP-083 — Akses bukti penyelesaian**
  - Dokumentasi dapat melihat lampiran dan riwayat penyelesaian sesuai scope.
  - Acceptance: role read-only tidak dapat mengubah atau menghapus lampiran.

### EPIC 9 — CLI usability, kualitas, dan rilis

- [ ] **PP-090 — Menu dan navigasi CLI**
  - Buat menu berdasarkan role, prompt konsisten, pagination sederhana bila perlu.
  - Acceptance: pengguna dapat kembali/logout tanpa menghentikan proses secara paksa.
- [ ] **PP-091 — Validasi input**
  - Validasi tanggal, angka, pilihan enum, email, dan input kosong.
  - Acceptance: input invalid meminta ulang dan tidak menyebabkan crash.
- [ ] **PP-092 — Unit tests domain/service**
  - Uji status, progres, deadline, permission, dan validasi.
  - Acceptance: semua aturan kritis mempunyai test positif dan negatif.
- [ ] **PP-093 — Integration tests MariaDB**
  - Uji repository, FK, transaksi, rollback, dan migration pada database test terpisah.
  - Acceptance: test tidak memakai database production/development.
- [ ] **PP-094 — Security review**
  - Periksa SQL injection, password hashing, permission bypass, path traversal, secret leakage, dan file permission.
  - Acceptance: semua temuan high/critical ditutup sebelum release.
- [ ] **PP-095 — Performance check**
  - Ukur query dashboard/filter/laporan pada dataset uji yang disepakati.
  - Target SKPL: respons maksimal 2 detik untuk 95% request pada beban 500 pengguna bersamaan. Target 500 pengguna bersamaan tidak otomatis dapat dibuktikan oleh aplikasi CLI lokal; dokumentasikan metode dan batas pengujian, dan jangan klaim lulus tanpa load test yang relevan.
- [ ] **PP-096 — Dokumentasi dan demo**
  - Lengkapi instalasi, setup DB, migration, seed, akun demo, menu, backup/restore, dan troubleshooting.
  - Acceptance: anggota tim lain dapat menjalankan proyek dari clone bersih.
- [ ] **PP-097 — MVP release**
  - Review semua FR MVP, test, issue, dan catatan keterbatasan.
  - Buat tag versi `v1.0.0` setelah persetujuan tim.
  - Acceptance: checklist release terpenuhi dan working tree bersih.

## 8. Urutan sprint dan estimasi

Mengikuti jadwal relatif SKPL (empat minggu). Penyesuaian task di bawah adalah rencana kerja, bukan tanggal komitmen.

| Periode | Fokus | Task utama | Deliverable |
|---|---|---|---|
| Minggu 1 | Planning & foundation | PP-001–016 | Repo, rancangan data, migration, koneksi DB |
| Minggu 2 | Core system & roles | PP-020–044 | Login, permission, event/divisi, tugas/PIC/checklist |
| Minggu 3 | Tracking & dashboard | PP-050–073 | Status, kendala, deadline, notifikasi, audit, dashboard |
| Minggu 4 | Reporting & finalization | PP-080–097 | CSV, pengujian, perbaikan, dokumentasi, MVP review |

Task dapat berjalan paralel setelah dependency terpenuhi. Jangan mulai UI menu yang membutuhkan data sebelum service/repository terkait siap.

## 9. Strategi Git, branch, dan commit

### Branch

- `main`: selalu stabil; hanya menerima perubahan yang sudah direview dan lulus test.
- `develop`: integrasi pekerjaan sprint (opsional jika alur tim memerlukan).
- `feature/PP-xxx-short-name`: satu task/fitur.
- `fix/PP-xxx-short-name`: perbaikan bug.
- `hotfix/PP-xxx-short-name`: perbaikan mendesak setelah rilis.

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
| 3 | `build: configure Python project and MariaDB driver` | Konfigurasi proyek/dependency |
| 4 | `feat(db): add MariaDB connection and migration runner` | Koneksi, transaksi, migration |
| 5 | `feat(db): create core schema and seed roles` | Tabel inti dan seed |
| 6 | `feat(auth): implement login and password hashing` | Login/logout |
| 7 | `feat(auth): enforce role-based permissions` | Authorization |
| 8 | `feat(events): manage events and divisions` | Event/divisi |
| 9 | `feat(tasks): add SOP task and PIC management` | CRUD tugas/PIC |
| 10 | `feat(tasks): support checklist and attachments` | Checklist/lampiran |
| 11 | `feat(tracking): add task status and issue workflow` | Status/kendala/eskalasi |
| 12 | `feat(audit): record task and master data changes` | Audit trail |
| 13 | `feat(monitoring): add deadline alerts and dashboard` | Deadline/notifikasi/dashboard |
| 14 | `feat(reports): export progress reports to CSV` | Laporan |
| 15 | `test: add unit and MariaDB integration coverage` | Test suite |
| 16 | `fix: resolve issues found during MVP verification` | Bug fix hasil pengujian |
| 17 | `docs: complete setup and release documentation` | Panduan akhir |
| 18 | `chore(release): prepare PlanPulse v1.0.0` | Release/tag |

### Prosedur commit **pre-fix** (wajib saat memperbaiki bug)

Tujuannya menjaga bukti kondisi bug sebelum perubahan, bukan memasukkan bug ke `main`.

1. Buat issue bug dengan langkah reproduksi, hasil aktual, hasil yang diharapkan, environment, dan dampak.
2. Buat branch `fix/PP-xxx-short-name` dari branch integrasi yang relevan.
3. Tambahkan regression test yang mereproduksi bug. Pastikan test gagal karena alasan yang benar.
4. Simpan kondisi sebelum perbaikan sebagai commit **pre-fix**:

```bash
git add tests/
git commit -m "test: reproduce PP-XXX regression before fix"
```

5. Terapkan perbaikan sekecil mungkin, lalu jalankan regression test dan seluruh test terkait.
6. Commit perbaikan:

```bash
git add src/ tests/
git commit -m "fix(<module>): resolve PP-XXX <short-description>"
```

7. Tambahkan test tambahan untuk edge case bila ditemukan, lalu commit terpisah:

```bash
git commit -am "test: cover PP-XXX edge cases"
```

8. Push branch dan buat PR. PR harus memperlihatkan commit pre-fix (test gagal) diikuti commit fix (test lulus), ringkasan root cause, bukti test, dan risiko regresi.
9. Setelah review dan CI lulus, squash/merge sesuai kebijakan tim. Jangan force-push atau menghapus bukti pre-fix sebelum review selesai.

**Jika bug ditemukan tanpa regression test:** jangan membuat commit palsu yang mengklaim merekam bug. Buat test reproduksi terlebih dahulu, commit sebagai pre-fix, lalu commit fix. Bila perubahan pre-fix hanya berupa snapshot diagnosis dan tidak ada test yang dapat mereproduksi, gunakan `chore: record pre-fix reproduction notes for PP-XXX` dan sertakan bukti reproduksi pada PR.

### Checklist setiap PR

- [ ] Terhubung dengan issue `PP-xxx`.
- [ ] Scope kecil dan satu tujuan.
- [ ] Tidak ada credential atau data pribadi.
- [ ] SQL menggunakan parameter binding.
- [ ] Permission diperiksa di service.
- [ ] Perubahan data penting menghasilkan audit log.
- [ ] Unit/integration test relevan lulus.
- [ ] Migration dan dampak schema dijelaskan.
- [ ] README/dokumentasi diperbarui bila perilaku berubah.

## 10. Definition of Done

Sebuah task dianggap selesai bila:

1. Acceptance criteria issue terpenuhi.
2. Implementasi mengikuti batasan Python CLI + MariaDB.
3. Validasi input dan permission tersedia.
4. Error ditangani dan tidak membocorkan informasi sensitif.
5. Test relevan lulus.
6. Migration/schema terdokumentasi jika ada perubahan DB.
7. Audit trail tersedia untuk perubahan yang diwajibkan.
8. Tidak ada secret, file lampiran operasional, atau export hasil uji yang ikut ter-commit.
9. PR telah direview dan terintegrasi ke branch tujuan.

## 11. Test plan dan kriteria penerimaan MVP

| Area | Skenario minimum | Hasil yang diharapkan |
|---|---|---|
| Login | Password benar/salah, akun nonaktif | Hanya akun aktif dengan password benar dapat masuk |
| Role | PIC mencoba kelola user atau dokumentasi mengubah tugas | Akses ditolak oleh service |
| Event/divisi | Divisi dibuat tanpa event valid | Ditolak oleh FK/validasi |
| Tugas/PIC | PIC tidak berada dalam scope divisi | Penetapan ditolak sesuai kebijakan |
| Status | Transisi status valid dan invalid | Transisi invalid ditolak; perubahan valid diaudit |
| Kendala | PIC lapor, koordinator tindak lanjut | Kendala dan histori tersimpan |
| Deadline | Tugas mendekati deadline/terlambat/selesai | Klasifikasi sesuai waktu dan status |
| Dashboard | Dataset dengan beberapa status | Persentase dan jumlah sesuai perhitungan |
| Filter | Gabungan filter divisi/status/PIC | Hanya record yang cocok ditampilkan |
| Audit | Perubahan gagal di tengah transaksi | Data dan audit sama-sama rollback |
| CSV | Ekspor per event/periode | File valid, scope sesuai permission |
| Lampiran | File valid, ekstensi ditolak, path traversal | File aman; path traversal ditolak |

### NFR MVP yang perlu diverifikasi

- **NFR-PE-01:** target SKPL maksimal 2 detik untuk 95% request pada 500 pengguna bersamaan. Lingkungan CLI lokal tidak merepresentasikan 500 sesi web; tim harus mendefinisikan skenario benchmark realistis dan mencatat keterbatasan.
- **NFR-PE-02:** operasi utama maksimal 2 detik pada beban normal.
- **NFR-US-01/02:** alur menu dan pembaruan tugas dapat dipahami; target orientasi SKPL kurang dari 15 menit perlu diuji dengan pengguna.
- **NFR-O-01:** setiap operasi memberi umpan balik sukses/gagal secara langsung di terminal.
- **NFR-SE-01/02:** autentikasi, otorisasi berbasis role, proteksi data, dokumentasi read-only.
- **NFR-MA-01:** struktur modular, dokumentasi, dan test memudahkan pemeliharaan.
- **NFR-PO-01:** kebutuhan browser desktop/tablet/smartphone tidak berlaku untuk aplikasi terminal; jangan dinyatakan lulus.

## 12. Setup developer (rencana)

Contoh alur lokal; sesuaikan perintah instalasi MariaDB dengan OS tim.

```bash
# 1. Clone repository
git clone <repository-url>
cd <repository-directory>

# 2. Buat virtual environment
python -m venv .venv

# Aktifkan:
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux/macOS:
source .venv/bin/activate

# 3. Install dependency proyek
python -m pip install -e .

# 4. Salin konfigurasi contoh
# Linux/macOS:
cp .env.example .env
# Windows:
copy .env.example .env

# 5. Buat database dan user MariaDB sesuai README setup DB
# 6. Jalankan migration
python -m planpulse db migrate

# 7. Buat akun admin awal melalui script aman
python scripts/create_admin.py

# 8. Jalankan aplikasi
python -m planpulse
```

Command `db migrate` dan script `create_admin.py` adalah target implementasi backlog, bukan fitur yang sudah tersedia sebelum task terkait selesai.

## 13. Konfigurasi environment

Contoh `.env.example` (tanpa credential asli):

```dotenv
PLANPULSE_DB_HOST=127.0.0.1
PLANPULSE_DB_PORT=3306
PLANPULSE_DB_NAME=planpulse
PLANPULSE_DB_USER=planpulse_app
PLANPULSE_DB_PASSWORD=change-me
PLANPULSE_TIMEZONE=Asia/Jakarta
PLANPULSE_ATTACHMENT_DIR=./data/attachments
PLANPULSE_LOG_LEVEL=INFO
```

Jangan commit `.env`. Untuk deployment lokal tim, buat akun database khusus aplikasi dengan privilege minimum pada database PlanPulse; hindari memakai akun `root`.

## 14. Backup, restore, dan operasional

- Buat backup MariaDB berkala menggunakan `mariadb-dump` dan simpan di luar repository.
- Backup direktori lampiran bersama database agar metadata tidak kehilangan file fisiknya.
- Uji restore pada database terpisah sebelum rilis.
- Jangan commit dump database, password, file lampiran, atau laporan berisi data operasional.
- Catat prosedur rotasi credential dan pemulihan akun admin.
- Untuk prototipe lokal, target availability dan backup disepakati sesuai kemampuan perangkat; jangan mengklaim SLA produksi.

## 15. Keputusan yang perlu dikunci tim sebelum implementasi

- [ ] Versi Python dan MariaDB yang dipakai semua anggota.
- [ ] Sistem operasi target dan cara instalasi MariaDB.
- [ ] Apakah PDF wajib tersedia pada MVP atau CSV cukup untuk milestone awal.
- [ ] Definisi ambang “mendekati deadline”.
- [ ] Aturan transisi status dan apakah tugas `ON_HOLD` membutuhkan alasan.
- [ ] Aturan PIC lintas divisi dan koordinator pengganti.
- [ ] Apakah deadline wajib untuk setiap tugas.
- [ ] Kebijakan arsip/soft delete untuk event, divisi, user, dan tugas.
- [ ] Batas ukuran dan tipe file lampiran.
- [ ] Zona waktu operasional event dan format tanggal CLI.
- [ ] Kebijakan akses audit trail bagi PIC.
- [ ] Apakah IT Admin boleh mengubah status tugas atau hanya mengelola akun.
- [ ] Dataset dan metode benchmark untuk NFR performa.

## 16. Traceability SKPL → implementasi

| SKPL | Modul / backlog |
|---|---|
| FR-01 Dashboard ringkasan progres | `dashboard_service`, PP-070–072 |
| FR-02 Filter & pencarian tugas | `task_service`/repository, PP-073 |
| FR-03 Audit trail | `audit_service`, PP-060–062 |
| FR-04 Kelola event & divisi | `event_service`, `division_service`, PP-030–032 |
| FR-05 Manajemen tugas & PIC | `task_service`, PP-040–043 |
| FR-06 Melihat/menerima tugas | `task_service`, PP-044 |
| FR-07 Pembaruan status | `task_service`, PP-050 |
| FR-08 Deadline/pengingat/tugas kritis | `dashboard_service`, `notification_service`, PP-053–054 |
| FR-09 Pelaporan kendala & eskalasi | `issue_service`, PP-051–052 |
| FR-10 Laporan progres/kendala/tugas selesai | `report_service`, PP-080–082 |
| FR-11 Akses bukti & riwayat | `file_storage`, `audit_service`, PP-043/062/083 |
| FR-12 Login, akun, role, hak akses | `auth_service`, `user_service`, PP-020–024 |

## 17. Referensi sumber

Rencana ini disusun berdasarkan dokumen **SKPL Sistem Monitoring Event Task — PlanPulse**, khususnya:

- Bab 1–3: tujuan, ruang lingkup, aktor, FR-01–FR-12, dan NFR MVP.
- Bab 5: DFD, proses login, event/divisi/tugas, status/kendala, dashboard/deadline, pelaporan, dan kamus data.
- Bab 6–8: Agile Scrum, tiga sprint, jadwal empat minggu, dan asumsi anggaran.
- Bab 9: rancangan Modular Monolith / 3-Tier serta database relasional 3NF.

Perubahan dari web/REST ke CLI dan pemilihan detail struktur Python/MariaDB pada README ini merupakan keputusan implementasi berdasarkan batasan teknologi yang diberikan, bukan kutipan literal dari SKPL.

## 18. Panduan kolaborasi untuk anggota tim

Bagian ini adalah panduan kerja Git untuk anggota yang baru bergabung. Panduan ini **tidak menambah atau mengubah task fitur PlanPulse**; tujuannya menyamakan cara setiap anggota mengambil kode, mengerjakan task, dan mengirim perubahan.

### 18.1. Persiapan sebelum clone

Pastikan perangkat sudah memiliki:

- Git.
- Python sesuai versi yang ditetapkan tim (Python 3.11+).
- XAMPP atau Laragon.
- Database MySQL/MariaDB yang tersedia melalui XAMPP/Laragon.
- Editor kode, misalnya VS Code.
- Akses ke repository Git tim.

Database server harus dijalankan sebelum aplikasi PlanPulse melakukan
operasi database.

XAMPP:
- Buka XAMPP Control Panel.
- Jalankan service MySQL.
- Pastikan status service berjalan.

Laragon:
- Buka Laragon.
- Jalankan Start All atau jalankan service database.
- Pastikan MySQL/MariaDB berjalan.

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

Jika tim menggunakan branch integrasi `develop`, pastikan branch tersebut tersedia. Jika tim memutuskan tidak menggunakan `develop`, gunakan `main` sebagai branch dasar sesuai kesepakatan pengelola repository. Jangan membuat branch dasar baru tanpa koordinasi.

### 18.3. Setup environment lokal

Dari folder repository:

```bash
# Buat virtual environment
python -m venv .venv

# Aktifkan di Windows PowerShell
.venv\Scripts\Activate.ps1

# Alternatif Linux/macOS
source .venv/bin/activate

# Perbarui pip dan install project beserta dependency
python -m pip install --upgrade pip
python -m pip install -e .
```

Salin `.env.example` menjadi `.env`, lalu isi konfigurasi lokal milik masing-masing anggota:

```bash
# Linux/macOS
cp .env.example .env

# Windows Command Prompt
copy .env.example .env
```

Jangan saling mengirim atau commit `.env` yang berisi password. Setiap anggota sebaiknya memakai database lokal masing-masing, misalnya `planpulse_dev_nama`, agar eksperimen satu orang tidak mengubah data anggota lain. Sesuaikan `PLANPULSE_DB_NAME` dan credential lokal di `.env`.

Jika task membutuhkan MariaDB, buat database dan user aplikasi lokal sesuai konfigurasi. Contoh SQL berikut dijalankan oleh administrator MariaDB lokal; ganti nama database/user/password sesuai kebutuhan:

```sql
CREATE DATABASE planpulse_dev
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE USER 'planpulse_app'@'localhost' IDENTIFIED BY 'ganti-password-lokal';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, REFERENCES
  ON planpulse_dev.* TO 'planpulse_app'@'localhost';
FLUSH PRIVILEGES;
```

Sesuaikan nama database dengan `.env`. Jangan gunakan akun `root` sebagai akun aplikasi. Jalankan migration/seed hanya jika command atau script tersebut sudah tersedia pada branch yang sedang digunakan. Perintah pada bagian Setup developer merupakan target implementasi backlog dan belum tentu tersedia pada setiap tahap pengerjaan.

Verifikasi instalasi dasar:

```bash
python -m pip show planpulse
python -m planpulse
```

Jika entry point atau modul belum selesai diimplementasikan pada branch tersebut, jalankan test/check yang tersedia dan lihat task terkait; jangan menganggap kegagalan fitur yang memang belum dibuat sebagai kesalahan setup.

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
 git switch -c feature/PP-020-login

# Contoh perbaikan bug
 git switch -c fix/PP-045-status-validation

# Contoh dokumentasi
 git switch -c docs/PP-001-contributor-guide
```

Ganti nomor dan deskripsi dengan ID task yang benar. Jangan mengerjakan langsung di `main` atau `develop`. Sebelum mengubah file, pastikan branch aktif sudah benar:

```bash
git branch --show-current
git status
```

### 18.6. Selama mengerjakan task

- Baca deskripsi issue, dependency, dan acceptance criteria sebelum coding.
- Batasi perubahan pada ruang lingkup task. Jika menemukan pekerjaan lain, buat/catat issue terpisah.
- Ikuti struktur folder, batas layer, format kode, dan aturan SQL pada README.
- Tambahkan atau perbarui test yang relevan.
- Jika mengubah schema database, sertakan migration dan jelaskan dampaknya pada PR. Jangan mengubah database anggota lain.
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
 git add src/planpulse/nama_file.py tests/nama_test.py

# Periksa apa yang akan di-commit
 git status
 git diff --cached

# Commit dengan Conventional Commits
 git commit -m "feat(auth): implement login for PP-020"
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
git push -u origin feature/PP-020-login
```

Untuk push berikutnya pada branch yang sama cukup:

```bash
git push
```

Push branch milik sendiri, bukan langsung ke `main`/`develop`. Jika push ditolak karena branch remote memiliki commit baru, jangan langsung memakai `--force`; ambil perubahan remote dan selesaikan integrasi dengan cara yang disepakati tim.

### 18.9. Buat Pull Request / Merge Request

Setelah push, buka halaman repository di Git hosting dan buat Pull Request (GitHub) atau Merge Request (GitLab):

- **Source/compare:** branch task milik sendiri.
- **Target/base:** `develop` jika tim menggunakan branch integrasi; jika tidak, `main`.
- Cantumkan ID issue/task, misalnya `PP-020`.
- Jelaskan tujuan, perubahan utama, cara menguji, hasil test, perubahan migration/config, dan risiko yang diketahui.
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
- Database/migration:
- Konfigurasi:
- Risiko/catatan:
```

### 18.10. Sinkronkan branch saat task masih dikerjakan

Jika branch dasar berubah ketika task sedang dikerjakan, ambil perubahan terbaru. Pilih satu cara integrasi sesuai kebijakan tim; jangan mencampur merge dan rebase tanpa memahami dampaknya.

Opsi merge (lebih mudah dipahami untuk anggota baru):

```bash
git fetch origin
git switch feature/PP-020-login
git merge origin/develop
```

Ganti `origin/develop` dengan `origin/main` jika tim tidak menggunakan `develop`. Selesaikan konflik jika ada, jalankan test lagi, lalu push branch.

Opsi rebase hanya jika tim menyepakatinya dan branch belum dipakai bersama:

```bash
git fetch origin
git switch feature/PP-020-login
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

Minta bantuan pemilik file/anggota terkait jika conflict menyangkut migration, aturan domain, permission, atau perubahan yang saling bertentangan. Jangan memilih salah satu versi secara membabi buta.

### 18.12. Setelah PR di-merge

Perbarui branch dasar lokal sebelum memulai task berikutnya:

```bash
git switch develop
git pull origin develop
```

Jika tim tidak menggunakan `develop`, gunakan `main`. Hapus branch task lokal setelah yakin PR sudah ter-merge dan tidak diperlukan lagi:

```bash
git branch -d feature/PP-020-login
```

Branch remote dapat dihapus melalui Git hosting atau dengan perintah berikut jika kebijakan tim mengizinkan:

```bash
git push origin --delete feature/PP-020-login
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
