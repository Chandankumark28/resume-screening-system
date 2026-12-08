-- Creates the application database and a least-privilege application user.
-- Run via scripts/setup_mysql.ps1 (Windows) or scripts/setup_mysql.sh, which
-- substitute the password from .env so it is never stored in this file.
CREATE DATABASE IF NOT EXISTS resume_screening CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'resume_app'@'localhost' IDENTIFIED BY '__APP_PASSWORD__';
CREATE USER IF NOT EXISTS 'resume_app'@'127.0.0.1' IDENTIFIED BY '__APP_PASSWORD__';
ALTER USER 'resume_app'@'localhost' IDENTIFIED BY '__APP_PASSWORD__';
ALTER USER 'resume_app'@'127.0.0.1' IDENTIFIED BY '__APP_PASSWORD__';
GRANT ALL PRIVILEGES ON resume_screening.* TO 'resume_app'@'localhost';
GRANT ALL PRIVILEGES ON resume_screening.* TO 'resume_app'@'127.0.0.1';
-- Django's test runner creates/drops a separate test database.
GRANT ALL PRIVILEGES ON test_resume_screening.* TO 'resume_app'@'localhost';
GRANT ALL PRIVILEGES ON test_resume_screening.* TO 'resume_app'@'127.0.0.1';
FLUSH PRIVILEGES;
