from flask import abort
import re
import secrets
import sqlite3
import time
from contextlib import closing
from datetime import timedelta
from pathlib import Path
from flask import Blueprint, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

bp = Blueprint("auth", __name__)
DB = Path(__file__).with_name("stockflow.db")
KEY = Path(__file__).with_name("secret.key")
fails = {}  # address: (wrong tries, time of last try)

def query(sql, values=()):
    with closing(sqlite3.connect(DB)) as db, db:
        return db.execute(sql, values).fetchone()

@bp.record_once
def setup(state):
    if not KEY.exists():
        KEY.write_text(secrets.token_hex(32))
    state.app.secret_key = KEY.read_text()
    state.app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    state.app.permanent_session_lifetime = timedelta(minutes=30)
    query("CREATE TABLE IF NOT EXISTS users (username TEXT UNIQUE, password TEXT)")

@bp.before_app_request
def require_login():
    origin = request.headers.get("Origin", "")
    if request.method == "POST" and origin.split("//")[-1] != request.host:
        abort(403)  # form sent from another website
    if request.endpoint in ("auth.login", "static"):
        return
    if not query("SELECT 1 FROM users WHERE username = ?", (session.get("user"),)):
        session.clear()
        return redirect(url_for("auth.login"))

def weakness(name, password):
    rules = [
        (len(password) >= 8, "at least 8 characters"),
        (re.search(r"[A-Z]", password), "an uppercase letter"),
        (re.search(r"[a-z]", password), "a lowercase letter"),
        (re.search(r"\d", password), "a number"),
        (re.search(r"[^A-Za-z0-9\s]", password), "a symbol"),
        (name.lower() not in password.lower(), "no username inside it"),
    ]
    missing = [text for ok, text in rules if not ok]
    return "Password needs: " + ", ".join(missing) if missing else None

def sign_in(name):
    session.clear()
    session.permanent = True
    session["user"] = name
    return redirect("/")

@bp.route("/login", methods=["GET", "POST"])
def login():
    error = None
    new = query("SELECT COUNT(*) FROM users")[0] == 0
    if request.method == "POST":
        name = request.form["username"].strip()
        password = request.form["password"]
        address = request.remote_addr
        count, last = fails.get(address, (0, 0))
        if time.time() - last > 300:
            count = 0

        if new:
            if len(name) < 3:
                error = "Username needs at least 3 characters."
            elif password != request.form.get("confirm"):
                error = "Passwords do not match."
            else:
                error = weakness(name, password)
            if not error:
                query("INSERT INTO users VALUES (?, ?)",
                      (name, generate_password_hash(password)))
                return sign_in(name)
        elif count >= 5:
            error = "Too many wrong tries. Wait 5 minutes."
        else:
            row = query("SELECT password FROM users WHERE username = ?", (name,))
            if row and check_password_hash(row[0], password):
                fails.pop(address, None)
                return sign_in(name)
            fails[address] = (count + 1, time.time())
            error = "Wrong username or password."
    return render_template("login.html", new=new, error=error)

@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("auth.login"))