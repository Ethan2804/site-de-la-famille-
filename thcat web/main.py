from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
import sqlite3
import hashlib
import os
from datetime import datetime

app = FastAPI()

# ---------------- Static & templates ----------------
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# ---------------- Sessions ----------------
app.add_middleware(
    SessionMiddleware,
    secret_key="CHANGE_ME_SECRET_KEY"
)

# ---------------- Database ----------------
DB = "users.db"

def init_db():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL,
            last_login TEXT,
            is_online INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()

# ---------------- Password security ----------------
def hash_password(password: str) -> str:
    salt = os.urandom(16)
    pwd_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt,
        100_000
    )
    return salt.hex() + ":" + pwd_hash.hex()

def verify_password(password: str, stored: str) -> bool:
    salt_hex, hash_hex = stored.split(":")
    salt = bytes.fromhex(salt_hex)
    pwd_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt,
        100_000
    )
    return pwd_hash.hex() == hash_hex

# ---------------- Pages ----------------
@app.get("/", response_class=HTMLResponse)
def auth_page(request: Request):
    return templates.TemplateResponse("signup.html", {"request": request})

@app.get("/home", response_class=HTMLResponse)
def home(request: Request):
    username = request.session.get("username")
    if not username:
        return RedirectResponse("/", status_code=302)

    return templates.TemplateResponse(
        "home.html",
        {"request": request, "user": username}
    )

@app.get("/settings", response_class=HTMLResponse)
def settings(request: Request):
    username = request.session.get("username")
    if not username:
        return RedirectResponse("/", status_code=302)

    return templates.TemplateResponse(
        "settings.html",
        {"request": request, "user": username}
    )

# ---------------- NAS (NOUVELLE VERSION PROPRE) ----------------
@app.get("/nas", response_class=HTMLResponse)
def nas_page(request: Request):
    username = request.session.get("username")
    if not username:
        return RedirectResponse("/", status_code=302)

    return templates.TemplateResponse(
        "nas.html",
        {"request": request, "user": username}
    )

# ---------------- Signup ----------------
@app.post("/signup")
def signup(request: Request, username: str = Form(...), password: str = Form(...)):
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    try:
        cur.execute(
            "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
            (username, hash_password(password), datetime.utcnow().isoformat())
        )
        user_id = cur.lastrowid
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(status_code=400, detail="Utilisateur déjà existant")

    conn.close()

    request.session["user_id"] = user_id
    request.session["username"] = username

    return RedirectResponse("/home", status_code=302)

# ---------------- Login ----------------
@app.post("/login")
def login(request: Request, username: str = Form(...), password: str = Form(...)):
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    cur.execute(
        "SELECT id, password_hash FROM users WHERE username = ?",
        (username,)
    )
    user = cur.fetchone()

    if not user or not verify_password(password, user[1]):
        conn.close()
        raise HTTPException(status_code=401, detail="Identifiants invalides")

    now = datetime.utcnow().isoformat()

    cur.execute(
        "UPDATE users SET last_login = ?, is_online = 1 WHERE id = ?",
        (now, user[0])
    )

    conn.commit()
    conn.close()

    request.session["user_id"] = user[0]
    request.session["username"] = username

    return RedirectResponse("/home", status_code=302)

# ---------------- Logout ----------------
@app.get("/logout")
def logout(request: Request):
    user_id = request.session.get("user_id")

    if user_id:
        conn = sqlite3.connect(DB)
        cur = conn.cursor()
        cur.execute(
            "UPDATE users SET is_online = 0 WHERE id = ?",
            (user_id,)
        )
        conn.commit()
        conn.close()

    request.session.clear()
    return RedirectResponse("/", status_code=302)

# ---------------- Users status API ----------------
@app.get("/users/status")
def users_status():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    cur.execute("""
        SELECT username, last_login
        FROM users
        ORDER BY last_login DESC
    """)

    rows = cur.fetchall()
    conn.close()

    now = datetime.utcnow()

    users = []
    for username, last_login in rows:
        online = False
        if last_login:
            last = datetime.fromisoformat(last_login)
            online = (now - last).total_seconds() < 300

        users.append({
            "username": username,
            "online": online,
            "last_login": last_login
        })

    return users

# ---------------- Ping ----------------
@app.get("/ping")
def ping(request: Request):
    user_id = request.session.get("user_id")
    if user_id:
        conn = sqlite3.connect(DB)
        cur = conn.cursor()
        cur.execute(
            "UPDATE users SET last_login = ? WHERE id = ?",
            (datetime.utcnow().isoformat(), user_id)
        )
        conn.commit()
        conn.close()
    return {"ok": True}

# ---------------- Startup ----------------
@app.on_event("startup")
def startup():
    init_db()
