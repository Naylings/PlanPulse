-- Schema database PlanPulse (11 tabel, 3NF) sesuai README bagian 5 dan 13.
-- Aman dijalankan ulang: semua perintah memakai IF NOT EXISTS.
-- Catatan ID: events/divisions/tasks/issues memakai kode teks (mis. EV001, D001,
-- T001) karena repositories menerima ID dari pengguna; tabel lain AUTO_INCREMENT.

CREATE DATABASE IF NOT EXISTS planpulse_db;
USE planpulse_db;

-- D1 Pengguna. users.division_id -> divisions ditambahkan lewat ALTER TABLE di bawah
-- karena divisions.coordinator_id menunjuk users (relasi melingkar).
CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    nama VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    salt VARCHAR(64) NOT NULL,
    role VARCHAR(20) NOT NULL,
    division_id VARCHAR(20) NULL,
    aktif TINYINT(1) NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- D2 Event
CREATE TABLE IF NOT EXISTS events (
    event_id VARCHAR(20) PRIMARY KEY,
    nama_event VARCHAR(100) NOT NULL,
    tanggal DATE NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'Persiapan'
);

-- D3 Divisi
CREATE TABLE IF NOT EXISTS divisions (
    division_id VARCHAR(20) PRIMARY KEY,
    nama_divisi VARCHAR(100) NOT NULL,
    coordinator_id INT NULL,
    FOREIGN KEY (coordinator_id) REFERENCES users(user_id) ON DELETE RESTRICT
);

ALTER TABLE users
    ADD CONSTRAINT fk_users_division
    FOREIGN KEY IF NOT EXISTS (division_id) REFERENCES divisions(division_id) ON DELETE SET NULL;

-- D4 Tugas
CREATE TABLE IF NOT EXISTS tasks (
    task_id VARCHAR(20) PRIMARY KEY,
    nama VARCHAR(150) NOT NULL,
    deskripsi TEXT,
    event_id VARCHAR(20) NOT NULL,
    division_id VARCHAR(20) NOT NULL,
    pic_id INT NOT NULL,
    deadline DATE NOT NULL,
    prioritas VARCHAR(20) NOT NULL DEFAULT 'Rendah',
    status VARCHAR(30) NOT NULL DEFAULT 'Belum Dimulai',
    FOREIGN KEY (event_id) REFERENCES events(event_id) ON DELETE RESTRICT,
    FOREIGN KEY (division_id) REFERENCES divisions(division_id) ON DELETE RESTRICT,
    FOREIGN KEY (pic_id) REFERENCES users(user_id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS task_checklists (
    checklist_id INT AUTO_INCREMENT PRIMARY KEY,
    task_id VARCHAR(20) NOT NULL,
    item VARCHAR(200) NOT NULL,
    selesai TINYINT(1) NOT NULL DEFAULT 0,
    FOREIGN KEY (task_id) REFERENCES tasks(task_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS task_attachments (
    attachment_id INT AUTO_INCREMENT PRIMARY KEY,
    task_id VARCHAR(20) NOT NULL,
    nama_file VARCHAR(200) NOT NULL,
    path VARCHAR(300) NOT NULL,
    diunggah_oleh INT NOT NULL,
    diunggah_pada DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES tasks(task_id) ON DELETE CASCADE,
    FOREIGN KEY (diunggah_oleh) REFERENCES users(user_id) ON DELETE RESTRICT
);

-- D5 Kendala
CREATE TABLE IF NOT EXISTS issues (
    issue_id VARCHAR(20) PRIMARY KEY,
    task_id VARCHAR(20) NOT NULL,
    pelapor_id INT NOT NULL,
    deskripsi TEXT NOT NULL,
    urgensi VARCHAR(20) NOT NULL,
    status_eskalasi VARCHAR(30) NOT NULL DEFAULT 'Dilaporkan',
    tindak_lanjut TEXT,
    dibuat DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES tasks(task_id) ON DELETE CASCADE,
    FOREIGN KEY (pelapor_id) REFERENCES users(user_id) ON DELETE RESTRICT
);

-- D6 Riwayat Perubahan (audit trail, FR-03)
CREATE TABLE IF NOT EXISTS change_history (
    history_id INT AUTO_INCREMENT PRIMARY KEY,
    task_id VARCHAR(20) NULL,  -- NULL untuk aksi non-tugas (akun, event, divisi)
    user_id INT NOT NULL,
    perubahan TEXT NOT NULL,
    waktu DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES tasks(task_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE RESTRICT
);

-- D7 Laporan
CREATE TABLE IF NOT EXISTS reports (
    report_id INT AUTO_INCREMENT PRIMARY KEY,
    jenis VARCHAR(30) NOT NULL,
    event_id VARCHAR(20) NULL,
    division_id VARCHAR(20) NULL,
    tgl_awal DATE NULL,
    tgl_akhir DATE NULL,
    format VARCHAR(5) NOT NULL,
    file_path VARCHAR(300) NULL,
    dibuat_oleh INT NOT NULL,
    dibuat_pada DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (dibuat_oleh) REFERENCES users(user_id) ON DELETE RESTRICT
);

-- D8 Notifikasi
CREATE TABLE IF NOT EXISTS notifications (
    notification_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    task_id VARCHAR(20) NULL,
    tipe VARCHAR(20) NOT NULL,
    pesan VARCHAR(300) NOT NULL,
    dibaca TINYINT(1) NOT NULL DEFAULT 0,
    dibuat DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- Hak akses per role (proses 1.3)
CREATE TABLE IF NOT EXISTS role_permissions (
    role VARCHAR(20) NOT NULL,
    fitur VARCHAR(50) NOT NULL,
    PRIMARY KEY (role, fitur)
);

-- Indeks untuk pencarian dan dashboard
CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_deadline ON tasks(deadline);
CREATE INDEX IF NOT EXISTS idx_tasks_division ON tasks(division_id);
CREATE INDEX IF NOT EXISTS idx_tasks_pic ON tasks(pic_id);
CREATE INDEX IF NOT EXISTS idx_issues_task ON issues(task_id);
CREATE INDEX IF NOT EXISTS idx_history_task ON change_history(task_id);
CREATE INDEX IF NOT EXISTS idx_notif_user ON notifications(user_id, dibaca);
