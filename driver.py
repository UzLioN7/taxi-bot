# handlers/driver.py
from database import get_conn

def get_approved_drivers():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, name, car_number, car_model, phone FROM drivers WHERE approved=1")
    rows = cur.fetchall()
    conn.close()
    return rows

def add_driver_to_db(uid, name, car_number, car_model, phone):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("INSERT OR REPLACE INTO drivers (id, name, car_number, car_model, phone, approved) VALUES (?, ?, ?, ?, ?, ?)",
                (uid, name, car_number, car_model, phone, 0))
    conn.commit()
    conn.close()
