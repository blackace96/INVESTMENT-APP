-- ========================================
-- Drop tables if needed (for fresh start)
-- ========================================
DROP TABLE IF EXISTS transactions;
DROP TABLE IF EXISTS investors;
DROP TABLE IF EXISTS users;

-- ========================================
-- Users table
-- ========================================
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    password TEXT NOT NULL
);

-- ========================================
-- Investors table
-- ========================================
CREATE TABLE IF NOT EXISTS investors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    user_id INTEGER NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- ========================================
-- Transactions table
-- ========================================
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    investor_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    date TEXT NOT NULL,
    type TEXT NOT NULL,
    amount REAL NOT NULL,
    notes TEXT,
    FOREIGN KEY (investor_id) REFERENCES investors(id),
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- ========================================
-- Indexes for faster queries by user
-- ========================================
CREATE INDEX IF NOT EXISTS idx_investors_user_id ON investors(user_id);
CREATE INDEX IF NOT EXISTS idx_transactions_user_id ON transactions(user_id);

-- ========================================
-- Insert default user
-- ========================================
INSERT INTO users (email, name, password)
VALUES ('admin@example.com', 'Admin User', 'adminpasswordhash');  -- <-- replace with hashed password

-- Get the ID of the user we just created
-- In SQLite shell you can use: SELECT id FROM users WHERE email='admin@example.com';

-- ========================================
-- Insert default investors (linked to user_id = 1)
-- ========================================
INSERT INTO investors (name, user_id) VALUES ('Investor 1', 1);
INSERT INTO investors (name, user_id) VALUES ('Investor 2', 1);
INSERT INTO investors (name, user_id) VALUES ('Investor 3', 1);

-- ========================================
-- If you have existing transactions, update them to have user_id = 1
-- ========================================
UPDATE transactions SET user_id = 1;

-- ========================================
-- Optional: verify data
-- ========================================
SELECT * FROM users;
SELECT * FROM investors;
SELECT * FROM transactions;
