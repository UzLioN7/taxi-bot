# handlers/admin.py
from database import get_conn

def add_group(chat_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("INSERT OR IGNORE INTO groups (chat_id) VALUES (?)", (chat_id,))
    conn.commit()
    conn.close()

def get_groups():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT chat_id FROM groups")
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows
