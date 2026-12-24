import sqlite3
import shutil
from pathlib import Path

DB = Path(__file__).with_name("stockflow.db")
BACKUP = Path(__file__).with_name("stockflow_backup_before_movement_reasons.db")

if not DB.exists():
    raise FileNotFoundError("stockflow.db was not found.")

if BACKUP.exists():
    raise FileExistsError(
        "Migration backup already exists. Do not overwrite it."
    )

shutil.copy2(DB, BACKUP)
print("Backup created:", BACKUP.name)

db = sqlite3.connect(DB)

try:
    db.execute("PRAGMA foreign_keys = OFF")
    db.execute("BEGIN")

    db.execute("""
        CREATE TABLE stock_movements_new (
            id INTEGER PRIMARY KEY,
            product_id INTEGER NOT NULL REFERENCES products(id),
            action TEXT NOT NULL CHECK (
                action IN (
                    'added',
                    'restock',
                    'sale',
                    'damaged',
                    'correction'
                )
            ),
            quantity INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            unit_price REAL
        )
    """)

    db.execute("""
        INSERT INTO stock_movements_new
            (id, product_id, action, quantity, created_at, unit_price)
        SELECT
            id, product_id, action, quantity, created_at, unit_price
        FROM stock_movements
    """)

    old_count = db.execute(
        "SELECT COUNT(*) FROM stock_movements"
    ).fetchone()[0]

    new_count = db.execute(
        "SELECT COUNT(*) FROM stock_movements_new"
    ).fetchone()[0]

    if old_count != new_count:
        raise RuntimeError("Record count mismatch. Migration cancelled.")

    db.execute("DROP TABLE stock_movements")
    db.execute("ALTER TABLE stock_movements_new RENAME TO stock_movements")

    db.commit()

    print("Migration successful.")
    print("Records preserved:", new_count)

except Exception:
    db.rollback()
    raise

finally:
    db.close()

print("Migration complete. Backup preserved.")
