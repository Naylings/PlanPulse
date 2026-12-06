-- Schema database PlanPulse untuk aplikasi CLI
-- Dijalankan melalui MariaDB client atau python -m planpulse database init

-- Buat database jika belum ada
CREATE DATABASE IF NOT EXISTS planpulse_db;
USE planpulse_db;

-- Tabel events
CREATE TABLE IF NOT EXISTS events (
    event_id VARCHAR(10) PRIMARY KEY,
    event_name VARCHAR(100) NOT NULL,
    start_date DATE,
    end_date DATE,
    status VARCHAR(30) NOT NULL DEFAULT 'Belum Mulai'
);

-- Tabel divisions
CREATE TABLE IF NOT EXISTS divisions (
    division_id VARCHAR(10) PRIMARY KEY,
    event_id VARCHAR(10) NOT NULL,
    division_name VARCHAR(100) NOT NULL,
    coordinator VARCHAR(100),
    FOREIGN KEY (event_id) REFERENCES events(event_id) ON DELETE CASCADE
);

-- Tabel tasks
CREATE TABLE IF NOT EXISTS tasks (
    task_id VARCHAR(10) PRIMARY KEY,
    event_id VARCHAR(10) NOT NULL,
    division_id VARCHAR(10),
    task_name VARCHAR(150) NOT NULL,
    pic VARCHAR(100),
    deadline DATE,
    priority VARCHAR(20) NOT NULL DEFAULT 'Rendah',
    status VARCHAR(30) NOT NULL DEFAULT 'Belum Mulai',
    FOREIGN KEY (event_id) REFERENCES events(event_id) ON DELETE CASCADE,
    FOREIGN KEY (division_id) REFERENCES divisions(division_id) ON DELETE SET NULL
);

-- Tabel issues
CREATE TABLE IF NOT EXISTS issues (
    issue_id VARCHAR(10) PRIMARY KEY,
    task_id VARCHAR(10) NOT NULL,
    reported_by VARCHAR(100),
    description TEXT NOT NULL,
    urgency VARCHAR(20),
    issue_status VARCHAR(30) NOT NULL DEFAULT 'Belum Diproses',
    FOREIGN KEY (task_id) REFERENCES tasks(task_id) ON DELETE CASCADE
);

-- Indeks untuk pencarian cepat
CREATE INDEX idx_events_status ON events(status);
CREATE INDEX idx_tasks_status ON tasks(status);
CREATE INDEX idx_tasks_priority ON tasks(priority);
CREATE INDEX idx_divisions_event ON divisions(event_id);
CREATE INDEX idx_issues_task ON issues(task_id);