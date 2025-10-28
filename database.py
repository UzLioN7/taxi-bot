# database.py
import sqlite3
from config import DB_NAME

def get_conn():
    return sqlite3.connect(DB_NAME, check_same_thread=False)

def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS admins (
        id INTEGER PRIMARY KEY
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS drivers (
        id INTEGER PRIMARY KEY,
        name TEXT,
        car_number TEXT,
        car_model TEXT,
        phone TEXT,
        approved INTEGER DEFAULT 0
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        user_name TEXT,
        direction TEXT,
        address TEXT,
        time_text TEXT,
        people TEXT,
        phone TEXT,
        status TEXT,
        driver_id INTEGER,
        rejected_drivers TEXT,
        created_at INTEGER
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS groups (
        chat_id INTEGER PRIMARY KEY
    )""")
    conn.commit()
    conn.close()

if __name__ == '__main__':
    init_db()
