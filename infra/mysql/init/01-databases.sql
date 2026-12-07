-- Bootstraps both service schemas. Flyway owns the table structure.
CREATE DATABASE IF NOT EXISTS bank_accounts
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE IF NOT EXISTS bank_payments
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'bankuser'@'%' IDENTIFIED BY 'bankpass';
GRANT ALL PRIVILEGES ON bank_accounts.* TO 'bankuser'@'%';
GRANT ALL PRIVILEGES ON bank_payments.* TO 'bankuser'@'%';
FLUSH PRIVILEGES;
