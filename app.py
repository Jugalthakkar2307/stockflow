import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)
DB = Path(__file__).with_name("stockflow.db")

def totals(db, before):
    return db.execute("""
        SELECT COUNT(*), COALESCE(SUM(stock), 0), COALESCE(SUM(stock * price), 0),
               COALESCE(SUM(stock <= reorder_level), 0)
        FROM (SELECT p.price, p.reorder_level, SUM(m.quantity) AS stock
              FROM products p JOIN stock_movements m ON m.product_id = p.id
              WHERE m.created_at < ? GROUP BY p.id)""", (before,)).fetchone()

def change(now, old):
    pct = round((now - old) / old * 100) if old else 0
    arrow = "↑" if pct > 0 else "↓" if pct < 0 else "→"
    return f"{arrow} {pct:+}%"

@app.route("/")
def dashboard():
    with closing(sqlite3.connect(DB)) as db:
        months = db.execute("""
            SELECT substr(created_at, 1, 7) AS month, SUM(quantity)
            FROM stock_movements GROUP BY month ORDER BY month""").fetchall()
        now = totals(db, "9999")
        old = totals(db, datetime.now().strftime("%Y-%m"))
        rows = db.execute("""
            SELECT c.name, COUNT(p.id) FROM categories c
            LEFT JOIN products p ON p.category_id = c.id
            GROUP BY c.id ORDER BY c.id""").fetchall()
        recent = db.execute("""
            SELECT m.created_at, p.name, m.action, m.quantity,
                   (SELECT SUM(quantity) FROM stock_movements
                    WHERE product_id = p.id) <= p.reorder_level
            FROM stock_movements m JOIN products p ON p.id = m.product_id
            ORDER BY m.created_at DESC, m.id DESC LIMIT 3""").fetchall()

    count, stock, value, low = now
    money = f"₹{value / 100000:.1f}L" if value >= 100000 else f"₹{value:,.0f}"
    cards = [
        ("Total Products", f"{count:,}", "bi-box", "blue", change(count, old[0]), 57),
        ("Total Stock", f"{stock:,}", "bi-database", "tan", change(stock, old[1]), 73),
        ("Inventory Value", money, "bi-currency-rupee", "sky", change(value, old[2]), 70),
        ("Low Stock Items", f"{low:02}", "bi-exclamation-triangle", "orange", change(low, old[3]), 57),
    ]

    running, labels, values = 0, [], []
    for month, qty in months:
        running += qty
        labels.append(datetime.strptime(month, "%Y-%m").strftime("%b"))
        values.append(running)
    overview = {"labels": labels[-6:], "values": values[-6:]}

    colors = ["#6c8a9b", "#dd8243", "#2b3a44", "#e8d3b9"]
    categories = [(name, round(n / count * 100) if count else 0, colors[i % 4])
                  for i, (name, n) in enumerate(rows)]

    words = {"added": "Product Added", "restock": "Stock Updated", "sale": "Stock Updated"}
    activities = [
        (datetime.strptime(date, "%Y-%m-%d %H:%M").strftime("%b %d, %Y • %I:%M %p"),
         name, words[action], f"{qty:+}", "Low Stock" if is_low else "Available")
        for date, name, action, qty, is_low in recent
    ]

    pct = round((stock - old[1]) / old[1] * 100) if old[1] else 0
    insight = f"{abs(pct)}% {'higher' if pct >= 0 else 'lower'}"

    return render_template("index.html", cards=cards, overview=overview,
                           categories=categories, activities=activities,
                           total_products=count, insight=insight)

@app.route("/products")
def products():
    q = request.args.get("q", "").strip()
    with closing(sqlite3.connect(DB)) as db:
        items = db.execute("""
            SELECT p.name, c.name, p.price, COALESCE(SUM(m.quantity), 0), p.reorder_level
            FROM products p
            JOIN categories c ON c.id = p.category_id
            LEFT JOIN stock_movements m ON m.product_id = p.id
            WHERE p.name LIKE ?
            GROUP BY p.id ORDER BY p.id DESC""", (f"%{q}%",)).fetchall()
    return render_template("products.html", items=items)

@app.route("/products/add", methods=["GET", "POST"])
def add_product():
    error = None
    with closing(sqlite3.connect(DB)) as db:
        categories = db.execute("SELECT id, name FROM categories").fetchall()
        if request.method == "POST":
            try:
                name = request.form["name"].strip()
                category = int(request.form["category"])
                price = float(request.form["price"])
                stock = int(request.form["stock"])
                level = int(request.form["level"])
                if not name or not 0 <= price < 1e9 or stock < 0 or level < 0:
                    raise ValueError
            except ValueError:
                error = "Please enter a name and valid positive numbers."
            else:
                with db:
                    new_id = db.execute(
                        "INSERT INTO products (name, category_id, price, reorder_level) VALUES (?, ?, ?, ?)",
                        (name, category, price, level)).lastrowid
                    db.execute(
                        "INSERT INTO stock_movements (product_id, action, quantity, created_at) VALUES (?, 'added', ?, ?)",
                        (new_id, stock, datetime.now().strftime("%Y-%m-%d %H:%M")))
                return redirect(url_for("products"))
    return render_template("add_product.html", categories=categories, error=error)

if __name__ == "__main__":
    app.run(debug=True)