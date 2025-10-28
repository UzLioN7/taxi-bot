# handlers/passenger.py
import re
import time
from database import get_conn

def extract_phone(text):
    m = re.search(r"(\+998\d{9}|\b9\d{8}\b)", text)
    return m.group(1) if m else None

def extract_time(text):
    m = re.search(r"([01]?\d|2[0-3]):[0-5]\d", text)
    return m.group(0) if m else None

def detect_direction(text):
    t = text.lower()
    if "toshkent" in t and "andijon" in t:
        if re.search(r"toshkent.*andijon", t):
            return "Toshkent ➡ Andijon"
        elif re.search(r"andijon.*toshkent", t):
            return "Andijon ➡ Toshkent"
        else:
            return "Toshkent ➡ Andijon"
    return None

def save_order_to_db(user_id, user_name, direction, address, time_text, people, phone):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""INSERT INTO orders (user_id, user_name, direction, address, time_text, people, phone, status, rejected_drivers, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (user_id, user_name, direction, address, time_text, people, phone, "open", "", int(time.time())))
    oid = cur.lastrowid
    conn.commit()
    conn.close()
    return oid
