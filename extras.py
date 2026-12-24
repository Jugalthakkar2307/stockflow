import sqlite3
from contextlib import closing
from pathlib import Path
from flask import Blueprint, jsonify

bp = Blueprint("extras", __name__)
DB = Path(__file__).with_name("stockflow.db")

@bp.route("/api/alerts")
def alerts():
    with closing(sqlite3.connect(DB)) as db:
        rows = db.execute("""
            SELECT p.name, COALESCE(SUM(m.quantity), 0) AS stock
            FROM products p LEFT JOIN stock_movements m ON m.product_id = p.id
            GROUP BY p.id HAVING stock <= p.reorder_level
            ORDER BY stock""").fetchall()
    return jsonify(rows)