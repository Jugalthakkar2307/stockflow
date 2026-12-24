import secrets
import sqlite3
from contextlib import closing
from pathlib import Path
from flask import Blueprint, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

bp = Blueprint("auth", __name__)
DB = Path(__file__).with_name("stockflow.db")
KEY = Path(__file__).with_name("secret.key")

@bp.record_once
def setup(state):
    if not KEY.exists():
        KEY.write_text(secrets.token_hex(32))
    state.app.secret_key = KEY.read_text()
    state.app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS users (username TEXT UNIQUE, password TEXT)")

@bp.before_app_request
def require_login():
    if request.endpoint not in ("auth.login", "static") and "user" not in session:
        return redirect(url_for("auth.login"))

@bp.route("/login", methods=["GET", "POST"])
def login():
    error = None
    with closing(sqlite3.connect(DB)) as db:
        new = db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
        if request.method == "POST":
            name = request.form["username"].strip()
            password = request.form["password"]
            if new:
                if name and len(password) >= 8:
                    with db:
                        db.execute("INSERT INTO users VALUES (?, ?)",
                                   (name, generate_password_hash(password)))
                    session["user"] = name
                    return redirect("/")
                error = "Enter a username and a password of at least 8 characters."
            else:
                row = db.execute("SELECT password FROM users WHERE username = ?", (name,)).fetchone()
                if row and check_password_hash(row[0], password):
                    session["user"] = name
                    return redirect("/")
                error = "Wrong username or password."
    return render_template("login.html", new=new, error=error)

@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("auth.login"))