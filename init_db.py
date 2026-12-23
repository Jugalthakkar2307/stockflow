import random
import sqlite3
from pathlib import Path

db = sqlite3.connect(Path(__file__).with_name("stockflow.db"))
random.seed(1)  # same sample data every time

db.executescript("""
DROP TABLE IF EXISTS stock_movements;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS categories;

CREATE TABLE categories (
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE NOT NULL
);
CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category_id INTEGER NOT NULL REFERENCES categories(id),
    price REAL NOT NULL CHECK (price >= 0),
    reorder_level INTEGER NOT NULL DEFAULT 10
);
CREATE TABLE stock_movements (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id),
    action TEXT NOT NULL CHECK (action IN ('added', 'restock', 'sale')),
    quantity INTEGER NOT NULL,   -- positive = in, negative = out
    created_at TEXT NOT NULL
);
""")

# category: (number of products, sample names)
catalog = {
    "Electronics": (45, ["Wireless Mouse", "Bluetooth Headphones", "Keyboard", "Charger", "Speaker"]),
    "Fashion": (36, ["Laptop Bag", "T-Shirt", "Wallet", "Cap"]),
    "Home & Living": (28, ["Table Lamp", "Cushion", "Wall Clock", "Water Bottle"]),
    "Others": (19, ["Notebook", "Pen Set", "Umbrella"]),
}

i = 0
for category, (count, names) in catalog.items():
    cat_id = db.execute("INSERT INTO categories (name) VALUES (?)", (category,)).lastrowid

    for n in range(count):
        name = f"{names[n % len(names)]} {n // len(names) + 1}"
        product_id = db.execute(
            "INSERT INTO products (name, category_id, price) VALUES (?, ?, ?)",
            (name, cat_id, random.randint(96, 296)),
        ).lastrowid

        # 8 low-stock products; the rest add up to a total of 2,450
        final = 5 if i % 16 == 0 else 21 if i <= 10 else 20
        stock = 0

        for month, share in zip(range(7, 13), [.61, .76, .86, .84, .87, 1]):
            target = round(final * share)
            sold = 0 if i % 16 == 8 else random.randint(1, 8)  # some never sell
            sold = max(sold, stock - target)
            received = target - stock + sold

            moves = [("added" if month == 7 else "restock", received, "05"),
                     ("sale", -sold, "20")]
            for action, qty, day in moves:
                if qty:
                    db.execute(
                        "INSERT INTO stock_movements (product_id, action, quantity, created_at) "
                        "VALUES (?, ?, ?, ?)",
                        (product_id, action, qty, f"2026-{month:02}-{day} 10:00"),
                    )
            stock = target
        i += 1

db.commit()

total, low, value = db.execute("""
    SELECT SUM(stock), SUM(stock <= reorder_level), SUM(stock * price)
    FROM (SELECT p.price, p.reorder_level, SUM(m.quantity) AS stock
          FROM products p JOIN stock_movements m ON m.product_id = p.id
          GROUP BY p.id)
""").fetchone()

print("Products:", i)
print("Total stock:", total)
print("Low stock:", low)
print("Inventory value:", value)
db.close()