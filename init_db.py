import sqlite3
from werkzeug.security import generate_password_hash

connection = sqlite3.connect("database.db")
cursor = connection.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    full_name TEXT NOT NULL
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS medicines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category TEXT,
    batch_number TEXT,
    quantity INTEGER NOT NULL DEFAULT 0,
    minimum_stock INTEGER NOT NULL DEFAULT 10,
    expiry_date TEXT NOT NULL
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    medicine_id INTEGER NOT NULL,
    transaction_type TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    transaction_date TEXT NOT NULL,
    performed_by TEXT,
    FOREIGN KEY (medicine_id) REFERENCES medicines (id)
)
""")

cursor.execute(
    "INSERT OR IGNORE INTO users (username, password_hash, full_name) VALUES (?, ?, ?)",
    ("pharmacist", generate_password_hash("admin123"), "Main Pharmacist"),
)

connection.commit()
connection.close()
print("Database created successfully")