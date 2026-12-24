
import sqlite3
from pathlib import Path

DB = Path(__file__).with_name("stockflow.db")

with sqlite3.connect(DB) as db:
    columns = [
        row[1]
        for row in db.execute("PRAGMA table_info(products)").fetchall()
    ]

    if "cost_price" not in columns:
        db.execute("ALTER TABLE products ADD COLUMN cost_price REAL")
        print("Added cost_price column.")
    else:
        print("cost_price column already exists.")

    # Temporary estimate for existing products.
    # Replace these values with actual purchase costs when known.
    db.execute("""
        UPDATE products
        SET cost_price = price
        WHERE cost_price IS NULL
    """)

    print("Existing products updated with estimated cost prices.")

print("Cost price migration completed.")
