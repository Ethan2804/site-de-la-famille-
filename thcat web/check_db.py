import sqlite3

DB = "users.db"

conn = sqlite3.connect(DB)
cur = conn.cursor()
cur.execute("SELECT * FROM users")
rows = cur.fetchall()

for row in rows:
    print(row)

conn.close()
