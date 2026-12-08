-- Seed data PlanPulse (MVP). Jalankan SETELAH schema.sql pada database kosong.
-- Semua akun demo memakai password: planpulse123
-- Deadline memakai CURDATE() agar demo selalu menampilkan tugas terlambat,
-- mendekati deadline (<= 3 hari), dan aman.
-- Seed ini mengasumsikan tabel users masih kosong (user_id 1-7 berurutan).
USE planpulse_db;

-- Akun demo (satu per role + koordinator/PIC divisi kedua untuk uji pembatasan divisi)
INSERT INTO users (nama, email, password_hash, salt, role, division_id, aktif) VALUES
('Ketua EO', 'pm@planpulse.test', '79b7751c2280f3a4d7493231199adbf6$9ad72f05bb6e963062741de4ef912d7ae8603470627e2bf4c26c477d4368a6c9', '79b7751c2280f3a4d7493231199adbf6', 'PM', NULL, 1),
('Koordinator Fadli', 'fadli@planpulse.test', 'f917a5b271c66f893494ed6e8857aa0c$658b6701a04d6969048ac62d956184b0f0fe62bcaa60b0ede070513e638ea2ac', 'f917a5b271c66f893494ed6e8857aa0c', 'KOORDINATOR', NULL, 1),
('PIC Raihan', 'raihan@planpulse.test', '6f3f45e66baea719e759deef6282c374$5991803a555f75930fede4940be68d6141f19fbe016c20620390ef6c219ac6a3', '6f3f45e66baea719e759deef6282c374', 'PIC', NULL, 1),
('Admin Azka', 'azka@planpulse.test', 'd4a6359348c8192a5925faaaf2facf1f$badff5f45cd4b2386d39fa7479c61865eba163df1fd074e44f811178f1450256', 'd4a6359348c8192a5925faaaf2facf1f', 'ADMIN', NULL, 1),
('Tim IT Naya', 'it@planpulse.test', '03acf821248602ee02a038827b6dced5$38ceb1ea3df125e1d0c531cef0c57a8c0a726fd0efb5374161fc9b1bfb90fda2', '03acf821248602ee02a038827b6dced5', 'IT', NULL, 1),
('Koordinator Humas', 'humas@planpulse.test', '373334b83bd7e2a02a06d5200f483f39$22f6d8db42918f250750ab453bcac3bf5b9d2777ca2f1533a376a69442617274', '373334b83bd7e2a02a06d5200f483f39', 'KOORDINATOR', NULL, 1),
('PIC Sinta', 'sinta@planpulse.test', '685ab08ae6314a9b887d99ad72ed5853$c9dff23757c1c08beb496656e015abd0213c5c7a4d60e1a3ee3d6c6e88bbe152', '685ab08ae6314a9b887d99ad72ed5853', 'PIC', NULL, 1);

-- 2 event
INSERT INTO events (event_id, nama_event, tanggal, status) VALUES
('EV001', 'Konferensi Nasional', DATE_ADD(CURDATE(), INTERVAL 14 DAY), 'Berjalan'),
('EV002', 'Workshop Konstruksi', DATE_ADD(CURDATE(), INTERVAL 45 DAY), 'Persiapan');

-- 4 divisi (koordinator = user_id 2 dan 6)
INSERT INTO divisions (division_id, nama_divisi, coordinator_id) VALUES
('D001', 'Acara', 2),
('D002', 'Humas', 6),
('D003', 'Logistik', NULL),
('D004', 'Teknis', NULL);

-- Kaitkan pengguna demo dengan divisinya
UPDATE users SET division_id = 'D001' WHERE user_id IN (2, 3);
UPDATE users SET division_id = 'D002' WHERE user_id IN (6, 7);

-- Tugas demo: ada yang terlambat, mendekati deadline, aman, dan selesai
INSERT INTO tasks (task_id, nama, deskripsi, event_id, division_id, pic_id, deadline, prioritas, status) VALUES
('T001', 'Siapkan venue', 'Pesan dan pastikan venue siap', 'EV001', 'D001', 3, DATE_ADD(CURDATE(), INTERVAL -2 DAY), 'Tinggi', 'Belum Dimulai'),
('T002', 'Konfirmasi pembicara', 'Pastikan kehadiran pembicara utama', 'EV001', 'D001', 3, DATE_ADD(CURDATE(), INTERVAL 2 DAY), 'Sedang', 'Sedang Dikerjakan'),
('T003', 'Registrasi peserta', 'Daftarkan dan catat peserta', 'EV001', 'D002', 7, DATE_ADD(CURDATE(), INTERVAL 1 DAY), 'Rendah', 'Belum Dimulai'),
('T004', 'Siapkan materi', 'Siapkan modul dan contoh', 'EV001', 'D003', 3, DATE_ADD(CURDATE(), INTERVAL -5 DAY), 'Sedang', 'Selesai'),
('T005', 'Laporan harian', 'Buat laporan progres harian', 'EV002', 'D004', 7, DATE_ADD(CURDATE(), INTERVAL -1 DAY), 'Rendah', 'Sedang Dikerjakan'),
('T006', 'Survei pasca-acara', 'Survei kepuasan setelah acara', 'EV002', 'D004', 7, DATE_ADD(CURDATE(), INTERVAL 30 DAY), 'Sedang', 'Belum Dimulai'),
('T007', 'Setup teknis', 'Pemasangan AV dan teknisi', 'EV001', 'D001', 3, DATE_ADD(CURDATE(), INTERVAL 3 DAY), 'Tinggi', 'Sedang Dikerjakan'),
('T008', 'Konsumsi peserta', 'Koordinasi makanan dan minuman', 'EV001', 'D003', 7, DATE_ADD(CURDATE(), INTERVAL 10 DAY), 'Rendah', 'Tertunda');

-- Kendala demo
INSERT INTO issues (issue_id, task_id, pelapor_id, deskripsi, urgensi, status_eskalasi) VALUES
('I001', 'T001', 3, 'Vendor venue belum konfirmasi', 'Tinggi', 'Dilaporkan'),
('I002', 'T003', 7, 'Pendaftaran melebihi kapasitas', 'Sedang', 'Ditindaklanjuti'),
('I003', 'T005', 7, 'Template laporan belum lengkap', 'Rendah', 'Dilaporkan');

-- Checklist demo
INSERT INTO task_checklists (task_id, item, selesai) VALUES
('T001', 'Konfirmasi paket venue', 0),
('T001', 'Cek kapasitas ruangan', 0),
('T003', 'Terdaftar di sistem', 1),
('T003', 'Bukti registrasi dilampirkan', 0),
('T005', 'Format laporan sesuai ketentuan', 1);

-- Riwayat perubahan demo (format sama dengan yang ditulis aplikasi)
INSERT INTO change_history (task_id, user_id, perubahan) VALUES
('T002', 3, 'Status diubah menjadi Sedang Dikerjakan'),
('T004', 3, 'Status diubah menjadi Selesai'),
('T007', 2, 'Status diubah menjadi Sedang Dikerjakan');

-- Notifikasi demo (tipe: Deadline / Kendala / Eskalasi)
INSERT INTO notifications (user_id, task_id, tipe, pesan) VALUES
(3, 'T001', 'Deadline', 'Tugas T001 sudah melewati deadline'),
(2, 'T001', 'Kendala', 'Kendala baru dilaporkan pada tugas T001'),
(7, 'T003', 'Deadline', 'Tugas T003 mendekati deadline');

-- Hak akses per role (disalin dari ROLE_PERMISSIONS di config.py)
INSERT INTO role_permissions (role, fitur) VALUES
('PM', 'dashboard'),
('PM', 'filter_cari'),
('PM', 'laporan'),
('PM', 'kelola_event'),
('PM', 'kelola_tugas'),
('PM', 'update_status'),
('PM', 'audit_trail'),
('PM', 'ekspor_pdf'),
('PM', 'ekspor_csv'),
('KOORDINATOR', 'dashboard'),
('KOORDINATOR', 'filter_cari'),
('KOORDINATOR', 'kelola_event'),
('KOORDINATOR', 'kelola_tugas'),
('KOORDINATOR', 'update_status'),
('PIC', 'update_status'),
('ADMIN', 'laporan'),
('ADMIN', 'audit_trail'),
('ADMIN', 'ekspor_pdf'),
('ADMIN', 'ekspor_csv'),
('IT', 'kelola_akun'),
('IT', 'ubah_role');
