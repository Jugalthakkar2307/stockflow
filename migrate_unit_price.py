
import sqlite3
from pathlib import Path

DB = Path(__file__).with_name("stockflow.db")

with sqlite3.connect(DB) as db:
    columns = {
        row[1]
        for row in db.execute("PRAGMA table_info(stock_movements)")
    }

    if "unit_price" not in columns:
        db.execute(
            "ALTER TABLE stock_movements ADD COLUMN unit_price REAL"
        )
        print("Added unit_price column.")
    else:
        print("unit_price column already exists.")

    updated = db.execute("""
        UPDATE stock_movements
        SET unit_price = (
            SELECT price
            FROM products
            WHERE products.id = stock_movements.product_id
        )
        WHERE action = 'sale'
          AND unit_price IS NULL
          AND EXISTS (
              SELECT 1
              FROM products
              WHERE products.id = stock_movements.product_id
          )
    """).rowcount

    print(f"Existing sales updated: {updated}")

print("Database migration completed.")
