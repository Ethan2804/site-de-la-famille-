import sqlite3
from main import hash_password, DB  # On récupère ta fonction hash_password

conn = sqlite3.connect(DB)
cur = conn.cursor()

username = "testuser"
password = "test123"

cur.execute(
    "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
    (username, hash_password(password), "2026-01-29T12:00:00")
)
conn.commit()
conn.close()
print("Utilisateur ajouté :", username)
