
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path
import pandas as pd
from flask import Blueprint, Response, render_template, request

bp = Blueprint("csv_tools", __name__)
DB = Path(__file__).with_name("stockflow.db")
COLUMNS = ["name", "category", "price", "stock", "reorder_level"]

@bp.route("/data/export")
def export():
    with closing(sqlite3.connect(DB)) as db:
        df = pd.read_sql_query("""
            SELECT p.name, c.name AS category, p.price,
                   COALESCE(SUM(m.quantity), 0) AS stock, p.reorder_level
            FROM products p JOIN categories c ON c.id = p.category_id
            LEFT JOIN stock_movements m ON m.product_id = p.id
            GROUP BY p.id""", db)
    return Response(df.to_csv(index=False).encode("utf-8-sig"), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=products.csv"})

def import_file(file):
    df = pd.read_csv(file, encoding="utf-8-sig")
    df.columns = df.columns.str.strip().str.lower()
    if not set(COLUMNS) <= set(df.columns):
        raise ValueError
    total = len(df)

    # Clean the data
    df = df[COLUMNS].dropna()
    for col in ["name", "category"]:
        df[col] = df[col].astype(str).str.strip()
    for col in ["price", "stock", "reorder_level"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df[(df["name"] != "") & df["price"].between(0, 1e9)
            & df["stock"].between(0, 100000) & df["reorder_level"].between(0, 100000)]

    added = 0
    with closing(sqlite3.connect(DB)) as db, db:
        ids = {n.lower(): i for i, n in db.execute("SELECT id, name FROM categories")}
        names = {n.lower() for (n,) in db.execute("SELECT name FROM products")}
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        for row in df.itertuples(index=False):
            cat = ids.get(row.category.lower())
            if cat is None or row.name.lower() in names:
                continue
            pid = db.execute(
                "INSERT INTO products (name, category_id, price, reorder_level) VALUES (?, ?, ?, ?)",
                (row.name, cat, float(row.price), int(row.reorder_level))).lastrowid
            db.execute(
                "INSERT INTO stock_movements (product_id, action, quantity, created_at) VALUES (?, 'added', ?, ?)",
                (pid, int(row.stock), now))
            names.add(row.name.lower())
            added += 1
    return f"{added} products added, {total - added} rows skipped."

@bp.route("/data", methods=["GET", "POST"])
def page():
    message = None
    if request.method == "POST":
        try:
            message = import_file(request.files["file"])
        except ValueError:
            message = "Could not read the file. Use a CSV with these columns: " + ", ".join(COLUMNS)
    return render_template("data.html", message=message)