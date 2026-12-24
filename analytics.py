import sqlite3
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from flask import Blueprint, render_template, request

bp = Blueprint("analytics", __name__)
DB = Path(__file__).with_name("stockflow.db")


def days_ago(days):
    return (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")


@bp.route("/analytics")
def page():
    days = request.args.get("days", 90, type=int)

    if days not in (30, 90, 180):
        days = 90

    start = days_ago(days)

    with closing(sqlite3.connect(DB)) as db:

        rows = db.execute("""
            SELECT
                p.name,
                p.price,
                COALESCE(p.cost_price, 0),
                p.reorder_level,
                COALESCE(SUM(m.quantity), 0),

                COALESCE(SUM(
                    CASE
                        WHEN m.action = 'sale'
                        AND m.created_at >= ?
                        THEN -m.quantity
                        ELSE 0
                    END
                ), 0),

                COALESCE(SUM(
                    CASE
                        WHEN m.action = 'sale'
                        AND m.created_at >= ?
                        THEN -m.quantity
                        ELSE 0
                    END
                ), 0),

                COALESCE(SUM(
                    CASE
                        WHEN m.action = 'sale'
                        AND m.created_at >= ?
                        THEN -m.quantity
                        ELSE 0
                    END
                ), 0),

                COALESCE(SUM(
                    CASE
                        WHEN m.action = 'sale'
                        AND m.created_at >= ?
                        THEN -m.quantity * COALESCE(m.unit_price, p.price)
                        ELSE 0
                    END
                ), 0),

                MIN(CASE WHEN m.action = 'added' THEN m.created_at END)

            FROM products p
            LEFT JOIN stock_movements m
                ON m.product_id = p.id

            GROUP BY p.id
        """, (
            days_ago(90),
            days_ago(60),
            start,
            start
        )).fetchall()

        monthly = db.execute("""
            SELECT
                substr(created_at, 1, 7) AS month,
                SUM(-quantity)
            FROM stock_movements
            WHERE action = 'sale'
            AND created_at >= ?
            GROUP BY month
            ORDER BY month
        """, (start,)).fetchall()

        by_category = db.execute("""
            SELECT
                c.name,
                ROUND(SUM(
                    -m.quantity * COALESCE(m.unit_price, p.price)
                ))
            FROM stock_movements m
            JOIN products p ON p.id = m.product_id
            JOIN categories c ON c.id = p.category_id
            WHERE m.action = 'sale'
            AND m.created_at >= ?
            GROUP BY c.id
            ORDER BY c.id
        """, (start,)).fetchall()

    reorder, dead, sales = [], [], []

    for name, price, cost_price, level, stock, sold90, sold60, sold, revenue, first in rows:

        days_left = round(stock / (sold / days)) if sold > 0 else None

        if stock <= level or (
            days_left is not None and days_left <= 14
        ):
            reorder.append((name, stock, days_left))

        if stock > 0 and sold60 == 0 and first and first < days_ago(60):
            dead.append((name, stock, stock * cost_price))

        sales.append((name, revenue))

    reorder.sort(key=lambda r: r[1])
    dead.sort(key=lambda r: r[2], reverse=True)
    sales.sort(key=lambda r: r[1], reverse=True)

    # ABC analysis using cumulative revenue after each product
    total = sum(revenue for _, revenue in sales)

    running = 0
    ranked = []

    counts = {
        "A": 0,
        "B": 0,
        "C": 0
    }

    for name, revenue in sales:

        running += revenue
        share = running / total if total > 0 else 1

        if revenue <= 0:
            group = "C"
        elif share <= 0.80:
            group = "A"
        elif share <= 0.95:
            group = "B"
        else:
            group = "C"

        counts[group] += 1
        ranked.append((name, revenue, group))

    trend = {
        "labels": [
            datetime.strptime(m, "%Y-%m").strftime("%b")
            for m, _ in monthly
        ],
        "values": [units for _, units in monthly],
    }

    if days == 30:
        best = sorted(
            [(r[0], r[7]) for r in rows if r[7] > 0],
            key=lambda r: r[1],
            reverse=True
        )[:8]

        trend = {
            "labels": [n for n, _ in best],
            "values": [u for _, u in best]
        }

    category = {
        "labels": [name for name, _ in by_category],
        "values": [revenue for _, revenue in by_category],
    }

    return render_template(
        "analytics.html",
        reorder=reorder,
        dead=dead,
        top=ranked[:10],
        counts=counts,
        days=days,
        trend=trend,
        category=category
    )
