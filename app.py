
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from flask import Flask, render_template, request, redirect, url_for, abort

app = Flask(__name__)
DB = Path(__file__).with_name("stockflow.db")


def totals(db, before):
    return db.execute("""
        SELECT
            COUNT(*),
            COALESCE(SUM(stock), 0),
            COALESCE(SUM(stock * cost_price), 0),
            COALESCE(SUM(stock <= reorder_level), 0)
        FROM (
            SELECT
                p.cost_price,
                p.reorder_level,
                SUM(m.quantity) AS stock
            FROM products p
            JOIN stock_movements m ON m.product_id = p.id
            WHERE m.created_at < ?
            GROUP BY p.id
        )
    """, (before,)).fetchone()


def change(now, old):
    pct = round((now - old) / old * 100) if old else 0
    arrow = "↑" if pct > 0 else "↓" if pct < 0 else "→"
    return f"{arrow} {pct:+}%"


def timestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def read_product(form):
    name = form["name"].strip()
    category = int(form["category"])
    price = float(form["price"])
    cost_price = float(form["cost_price"])
    level = int(form["level"])

    if (
        not name
        or not 0 <= price < 1e9
        or not 0 <= cost_price < 1e9
        or level < 0
    ):
        raise ValueError

    return name, category, price, cost_price, level


@app.route("/")
def dashboard():
    with closing(sqlite3.connect(DB)) as db:
        months = db.execute("""
            SELECT substr(created_at, 1, 7) AS month, SUM(-quantity)
            FROM stock_movements
            WHERE action = 'sale'
              AND created_at >= date('now', 'start of month', '-5 months')
            GROUP BY month
            ORDER BY month
        """).fetchall()

        now = totals(db, "9999")
        old = totals(db, datetime.now().strftime("%Y-%m"))

        rows = db.execute("""
            SELECT c.name, COUNT(p.id)
            FROM categories c
            LEFT JOIN products p ON p.category_id = c.id
            GROUP BY c.id
            ORDER BY c.id
        """).fetchall()

        recent = db.execute("""
            SELECT
                m.created_at,
                p.name,
                m.action,
                m.quantity,
                (
                    SELECT SUM(quantity)
                    FROM stock_movements
                    WHERE product_id = p.id
                ) <= p.reorder_level
            FROM stock_movements m
            JOIN products p ON p.id = m.product_id
            ORDER BY m.created_at DESC, m.id DESC
            LIMIT 20
        """).fetchall()

    count, stock, value, low = now

    money = (
        f"₹{value / 100000:.1f}L"
        if value >= 100000
        else f"₹{value:,.0f}"
    )

    cards = [
        ("Total Products", f"{count:,}", "bi-box", "blue", change(count, old[0]), 57),
        ("Total Stock", f"{stock:,}", "bi-database", "tan", change(stock, old[1]), 73),
        ("Inventory Value", money, "bi-currency-rupee", "sky", change(value, old[2]), 70),
        ("Low Stock Items", f"{low:02}", "bi-exclamation-triangle", "orange", change(low, old[3]), 57),
    ]

    labels, values = [], []

    for month, qty in months:
        labels.append(datetime.strptime(month, "%Y-%m").strftime("%b"))
        values.append(qty)

    overview = {
        "labels": labels[-6:],
        "values": values[-6:]
    }

    colors = ["#6c8a9b", "#dd8243", "#2b3a44", "#e8d3b9"]

    categories = [
        (name, round(n / count * 100) if count else 0, colors[i % 4])
        for i, (name, n) in enumerate(rows)
    ]

    words = {
        "added": "Product Added",
        "restock": "Stock Restocked",
        "sale": "Product Sold",
        "damaged": "Stock Damaged",
        "correction": "Stock Correction"
    }

    activities = [
        (
            datetime.strptime(date, "%Y-%m-%d %H:%M").strftime(
                "%b %d, %Y • %I:%M %p"
            ),
            name,
            words.get(action, "Stock Updated"),
            f"{qty:+}",
            "Low Stock" if is_low else "Available"
        )
        for date, name, action, qty, is_low in recent
    ]

    pct = round((stock - old[1]) / old[1] * 100) if old[1] else 0
    insight = f"{abs(pct)}% {'higher' if pct >= 0 else 'lower'}"

    return render_template(
        "index.html",
        cards=cards,
        overview=overview,
        categories=categories,
        activities=activities,
        total_products=count,
        insight=insight
    )


@app.route("/products")
def products():
    q = request.args.get("q", "").strip()

    with closing(sqlite3.connect(DB)) as db:
        items = db.execute("""
            SELECT
                p.id,
                p.name,
                c.name,
                p.price,
                COALESCE(SUM(m.quantity), 0),
                p.reorder_level
            FROM products p
            JOIN categories c ON c.id = p.category_id
            LEFT JOIN stock_movements m ON m.product_id = p.id
            WHERE p.name LIKE ?
            GROUP BY p.id
            ORDER BY p.id DESC
        """, (f"%{q}%",)).fetchall()

    return render_template("products.html", items=items)


@app.route("/products/add", methods=["GET", "POST"])
def add_product():
    error = None

    with closing(sqlite3.connect(DB)) as db:
        categories = db.execute(
            "SELECT id, name FROM categories"
        ).fetchall()

        if request.method == "POST":
            try:
                data = read_product(request.form)
                stock = int(request.form["stock"])

                if stock < 0:
                    raise ValueError

            except (ValueError, KeyError):
                error = "Please enter valid product details and prices."

            else:
                with db:
                    new_id = db.execute("""
                        INSERT INTO products
                            (name, category_id, price, cost_price, reorder_level)
                        VALUES (?, ?, ?, ?, ?)
                    """, data).lastrowid

                    db.execute("""
                        INSERT INTO stock_movements
                            (product_id, action, quantity, created_at)
                        VALUES (?, 'added', ?, ?)
                    """, (new_id, stock, timestamp()))

                return redirect(url_for("products"))

    return render_template(
        "add_product.html",
        categories=categories,
        error=error
    )


@app.route("/products/<int:pid>/edit", methods=["GET", "POST"])
def edit_product(pid):
    error = None

    with closing(sqlite3.connect(DB)) as db:
        product = db.execute("""
            SELECT
                name,
                category_id,
                price,
                cost_price,
                reorder_level
            FROM products
            WHERE id = ?
        """, (pid,)).fetchone()

        if product is None:
            abort(404)

        categories = db.execute(
            "SELECT id, name FROM categories"
        ).fetchall()

        if request.method == "POST":
            try:
                data = read_product(request.form)

            except (ValueError, KeyError):
                error = "Please enter valid product details and prices."

            else:
                with db:
                    db.execute("""
                        UPDATE products
                        SET
                            name = ?,
                            category_id = ?,
                            price = ?,
                            cost_price = ?,
                            reorder_level = ?
                        WHERE id = ?
                    """, (*data, pid))

                return redirect(url_for("products"))

    return render_template(
        "edit_product.html",
        product=product,
        categories=categories,
        error=error
    )


@app.route("/products/<int:pid>/delete", methods=["POST"])
def delete_product(pid):
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute(
            "DELETE FROM stock_movements WHERE product_id = ?",
            (pid,)
        )
        db.execute(
            "DELETE FROM products WHERE id = ?",
            (pid,)
        )

    return redirect(url_for("products"))


@app.route("/products/<int:pid>/stock", methods=["POST"])
def update_stock(pid):
    try:
        qty = int(request.form["qty"])
        direction = request.form.get("direction")

        if not 0 < qty <= 100000:
            raise ValueError

        if direction not in ("in", "out"):
            raise ValueError

    except (ValueError, KeyError):
        return redirect(url_for("products", error=1))

    if direction == "in":
        action = "restock"
        movement_qty = qty

    else:
        action = request.form.get("reason")

        if action not in ("sale", "damaged", "correction"):
            return redirect(url_for("products", error=1))

        movement_qty = -qty

    with closing(sqlite3.connect(DB)) as db, db:
        saved = db.execute("""
            INSERT INTO stock_movements
                (product_id, action, quantity, created_at, unit_price)
            SELECT
                id,
                ?,
                ?,
                ?,
                CASE WHEN ? = 'sale' THEN price ELSE NULL END
            FROM products
            WHERE id = ?
            AND (
                SELECT COALESCE(SUM(quantity), 0)
                FROM stock_movements
                WHERE product_id = ?
            ) + ? >= 0
        """, (
            action,
            movement_qty,
            timestamp(),
            action,
            pid,
            pid,
            movement_qty
        )).rowcount

    return redirect(
        url_for("products", error=None if saved else 1)
    )


from analytics import bp
app.register_blueprint(bp)

from csv_tools import bp as csv_bp
app.register_blueprint(csv_bp)

from extras import bp as extras_bp
app.register_blueprint(extras_bp)

from auth import bp as auth_bp
app.register_blueprint(auth_bp)


if __name__ == "__main__":
    app.run(debug=False)
