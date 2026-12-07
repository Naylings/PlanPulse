-- Seed data PlanPulse Version 1 (MVP)
-- All demo account passwords below are: planpulse123

-- Demo users per role
-- PM (Project Manager / Ketua EO)
INSERT INTO users (nama, email, password_hash, salt, role, division_id, aktif)
VALUES ('Admin PM', 'pm@planpulse.test', '758a0f053825e42f67b9288736c391ae$d07398784572094e60d482024e07d46e014ddd46d98d472be58c1b436dd7247c', '758a0f053825e42f67b9288736c391ae', 'PM', NULL, TRUE);

-- KOORDINATOR (Division Coordinator)
INSERT INTO users (nama, email, password_hash, salt, role, division_id, aktif)
VALUES ('Koordinator Fadli', 'fadli@planpulse.test', '00d79581101a64100642719b646415d4$9f1a75f332aa6559858636d7b1ab52a60a227bf605842399394b3a3ba8fb7ca7', '00d79581101a64100642719b646415d4', 'KOORDINATOR', NULL, TRUE);

-- PIC (Staff Divisi)
INSERT INTO users (nama, email, password_hash, salt, role, division_id, aktif)
VALUES ('PIC Raihan', 'raihan@planpulse.test', 'f79dd9cab22a35979dcbcdf079b77c9d$4e33a4bd2098c349af250133539334fca2a2ae493ad3b29ec02eeb8fc822dc87', 'f79dd9cab22a35979dcbcdf079b77c9d', 'PIC', NULL, TRUE);

-- ADMIN
INSERT INTO users (nama, email, password_hash, salt, role, division_id, aktif)
VALUES ('Admin Azka', 'azka@planpulse.test', '342e5c30fdb39c20396d73d559861e0b$a8fe7b9fc681a3e82efb0992675ea17ac1746d15fd78403415c4e0444344e6bb', '342e5c30fdb39c20396d73d559861e0b', 'ADMIN', NULL, TRUE);

-- IT (Development Team)
INSERT INTO users (nama, email, password_hash, salt, role, division_id, aktif)
VALUES ('IT Azka', 'it@planpulse.test', 'ffb1ff9e80cdc7d41c9285af88d738f2$74ac8a42a65307bd2c3eb9686275cb3824d6dcd22fc5f8cbb573076a77286867', 'ffb1ff9e80cdc7d41c9285af88d738f2', 'IT', NULL, TRUE);

-- 2 Events
INSERT INTO events (event_id, nama_event, tanggal, status)
VALUES ('EV001', 'National Conference', '2026-12-20', 'Running'),
       ('EV002', 'Workshop Construction', '2027-01-15', 'Preparation');

-- 4 Divisions
INSERT INTO divisions (division_id, nama_divisi, coordinator_id)
VALUES ('D001', 'Events', 2),
       ('D002', 'Communications', NULL),
       ('D003', 'Logistics', NULL),
       ('D004', 'Technical', NULL);

-- Link coordinators and PIC demo to division D001
UPDATE users SET division_id = 'D001' WHERE user_id IN (2, 3);

-- Demo tasks
INSERT INTO tasks (task_id, nama, deskripsi, event_id, division_id, pic_id, deadline, prioritas, status)
VALUES ('T001', 'Prepare venue', 'Book and ensure venue is ready', 'EV001', 'D001', 3, '2026-12-09', 'High', 'Not Started'),
       ('T002', 'Confirm speaker', 'Ensure main speaker attendance', 'EV001', 'D001', 3, '2026-12-10', 'Medium', 'In Progress'),
       ('T003', 'Register participants', 'Register and record participants', 'EV001', 'D002', 2, '2026-12-14', 'Low', 'Not Started'),
       ('T004', 'Prepare materials', 'Prepare modules and samples', 'EV001', 'D003', 2, '2026-12-16', 'Medium', 'Done'),
       ('T005', 'Daily report', 'Create daily progress report', 'EV002', 'D004', 3, '2026-12-08', 'Low', 'Not Started'),
       ('T006', 'Post-event survey', 'Satisfaction survey after event', 'EV002', 'D004', 3, '2027-01-20', 'Medium', 'Not Started'),
       ('T007', 'Technical setup', 'AV setup and technicians', 'EV001', 'D001', 1, '2026-12-12', 'High', 'In Progress'),
       ('T008', 'Participant meals', 'Coordinate food and drinks', 'EV001', 'D002', 2, '2026-12-18', 'Low', 'On Hold');

-- Some issues/constraints
INSERT INTO issues (issue_id, task_id, pelapor_id, deskripsi, urgensi, status_eskalasi)
VALUES ('I001', 'T001', 3, 'Venue vendor has not confirmed', 'High', 'Reported'),
       ('I002', 'T003', 2, 'Participant registration exceeds capacity', 'Medium', 'In Progress'),
       ('I003', 'T005', 3, 'Report template not yet complete', 'Low', 'Reported');

-- Task checklists
INSERT INTO task_checklists (task_id, item, selesai)
VALUES ('T001', 'Confirm venue package', FALSE),
       ('T001', 'Check room capacity', FALSE),
       ('T003', 'Registered in system', TRUE),
       ('T003', 'Registration proof attached', FALSE),
       ('T005', 'Report format per regulations', TRUE);

-- Task attachments
INSERT INTO task_attachments (task_id, nama_file, path, diunggah_oleh)
VALUES ('T001', 'venue_contract.pdf', 'attachments/venue_contract.pdf', 1),
       ('T005', 'daily_report_template.pdf', 'attachments/daily_report_template.pdf', 3);

-- Change history (samples)
INSERT INTO change_history (task_id, user_id, perubahan)
VALUES ('T001', 1, 'Status changed to In ProgressIn Progress'),
       ('T003', 2, 'Status changed to In ProgressIn Progress'),
       ('T005', 3, 'Status changed to Not Started');

-- Reports
INSERT INTO reports (jenis, event_id, division_id, dibuat_oleh, format)
VALUES ('Progress', 'EV001', 'D001', 1, 'CSV'),
       ('Issue', NULL, NULL, 4, 'PDF');

-- Notifications
INSERT INTO notifications (user_id, task_id, tipe, pesan)
VALUES (3, 'T001', 'Deadline', 'Task T001 deadline approaching'),
       (2, 'T001', 'Issue', 'New issue reported on task T001');

-- Role permissions according to README Section 4 matrix
-- PM: all features except manage accounts and change roles
INSERT INTO role_permissions (role, fitur) VALUES
('PM', 'dashboard'), ('PM', 'filter_cari'), ('PM', 'laporan'),
('PM', 'kelola_event'), ('PM', 'kelola_tugas'), ('PM', 'update_status'),
('PM', 'audit_trail'), ('PM', 'ekspor_pdf'), ('PM', 'ekspor_csv'),
-- KOORDINATOR: events, tasks, status, dashboard, filter
('KOORDINATOR', 'dashboard'), ('KOORDINATOR', 'filter_cari'),
('KOORDINATOR', 'kelola_event'), ('KOORDINATOR', 'kelola_tugas'),
-- PIC: update own tasks only
('PIC', 'update_status'),
-- ADMIN: read reports, audit trail, and export
('ADMIN', 'laporan'), ('ADMIN', 'audit_trail'),
('ADMIN', 'ekspor_pdf'), ('ADMIN', 'ekspor_csv'),
-- IT: manage accounts and roles
('IT', 'kelola_akun'), ('IT', 'ubah_role');