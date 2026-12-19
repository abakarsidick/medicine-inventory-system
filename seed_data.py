import sqlite3
from datetime import date, timedelta

today = date.today()

samples = [
    ("Amoxicillin", "Antibiotic", "B001", 120, 20, today + timedelta(days=300)),
    ("Paracetamol", "Painkiller", "B002", 8, 30, today + timedelta(days=200)),
    ("Ibuprofen", "Painkiller", "B003", 60, 20, today + timedelta(days=20)),
    ("Metronidazole", "Antibiotic", "B004", 15, 15, today + timedelta(days=400)),
    ("Oral Rehydration Salts", "Rehydration", "B005", 200, 50, today + timedelta(days=500)),
    ("Artemether-Lumefantrine", "Antimalarial", "B006", 5, 25, today + timedelta(days=90)),
    ("Cough Syrup", "Respiratory", "B007", 40, 10, today - timedelta(days=15)),
    ("Insulin", "Diabetes", "B008", 30, 10, today + timedelta(days=10)),
]

connection = sqlite3.connect("database.db")
for name, category, batch, qty, minimum, expiry in samples:
    connection.execute(
        """INSERT INTO medicines
           (name, category, batch_number, quantity, minimum_stock, expiry_date)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (name, category, batch, qty, minimum, expiry.isoformat()),
    )
connection.commit()
connection.close()
print("Sample medicines added")