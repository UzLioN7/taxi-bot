# main.py - professional taxi bot (telebot + sqlite)
import telebot
from telebot import types
import re
import time
from config import TOKEN, ADMINS
from database import init_db, get_conn
from handlers.passenger import extract_phone, extract_time, detect_direction, save_order_to_db
from handlers.driver import get_approved_drivers, add_driver_to_db
from handlers.admin import add_group, get_groups

init_db()
bot = telebot.TeleBot(TOKEN)

def get_order(order_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, user_id, user_name, direction, address, time_text, people, phone, status, driver_id FROM orders WHERE id=?", (order_id,))
    row = cur.fetchone()
    conn.close()
    return row

def record_rejection(order_id, driver_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT rejected_drivers FROM orders WHERE id=?", (order_id,))
    row = cur.fetchone()
    current = row[0] or ""
    lst = [x for x in current.split(",") if x]
    if str(driver_id) not in lst:
        lst.append(str(driver_id))
    cur.execute("UPDATE orders SET rejected_drivers=? WHERE id=?", (",".join(lst), order_id))
    conn.commit()
    conn.close()

def driver_rejected_before(order_id, driver_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT rejected_drivers FROM orders WHERE id=?", (order_id,))
    row = cur.fetchone()
    conn.close()
    if not row or not row[0]:
        return False
    return str(driver_id) in row[0].split(",")

def assign_order(order_id, driver_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE orders SET status='assigned', driver_id=? WHERE id=?", (driver_id, order_id))
    conn.commit()
    conn.close()

# passenger single-message handler
@bot.message_handler(func=lambda m: isinstance(m.text, str) and 'toshkent' in m.text.lower() and 'andijon' in m.text.lower())
def handle_order_message(m):
    text = m.text.strip()
    direction = detect_direction(text)
    phone = extract_phone(text)
    time_text = extract_time(text)
    people_m = re.search(r"(\d+)\s*kishi", text.lower())
    people = people_m.group(1) + " kishi" if people_m else None
    # build address by removing known parts
    address = text
    address = re.sub(r"(?i)toshkent\s*(dan|dan|ga)?|(?i)andijon\s*(ga|dan)?", "", address)
    if phone: address = address.replace(phone, "")
    if time_text: address = address.replace(time_text, "")
    if people: address = address.replace(people, "")
    address = re.sub(r"[,;]+", ",", address).strip(', ').strip()
    if not (direction and phone and time_text and people and address):
        bot.send_message(m.chat.id, "Iltimos bitta xabarda: yo'nalish, aniq manzil, necha kishi, vaqt (HH:MM) va telefon kiriting. Masalan: Toshkentdan Andijonga, Chilonzor 21, 3 kishi, 22:00, +998901234567")
        return
    oid = save_order_to_db(m.from_user.id, m.from_user.first_name or '', direction, address, time_text, people, phone)
    bot.send_message(m.chat.id, f"✅ Buyurtma qabul qilindi. ID: {oid}")
    # notify approved drivers
    drivers = get_approved_drivers()
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("✅ Qabul qilish", callback_data=f"driver_accept_{oid}"), types.InlineKeyboardButton("❌ Rad etish", callback_data=f"driver_reject_{oid}")) 
    text_notify = f"🆕 Buyurtma #{oid}\n{direction}\nManzil: {address}\nVaqt: {time_text}\nYo'lovchilar: {people}\nTel: {phone}"
    for d in drivers:
        try:
            bot.send_message(d[0], text_notify, reply_markup=kb)
        except Exception:
            pass
    # post to groups
    for gid in get_groups():
        try:
            bot.send_message(gid, text_notify)
        except Exception:
            pass

# driver registration command
@bot.message_handler(commands=['register_driver'])
def cmd_reg_driver(m):
    bot.send_message(m.chat.id, "Iltimos: Ism, Mashina raqami, Mashina rusumi, Telefon (bitta xabarda, vergul bilan)") 
    bot.register_next_step_handler(m, process_driver_registration)

def process_driver_registration(m):
    parts = [p.strip() for p in m.text.split(',')]
    if len(parts) < 4:
        bot.send_message(m.chat.id, "Iltimos to'liq formatda yuboring: Ism, Mashina raqami, Mashina rusumi, Telefon")
        return
    name, car_number, car_model, phone = parts[0], parts[1], parts[2], parts[3]
    add_driver_to_db(m.from_user.id, name, car_number, car_model, phone)
    bot.send_message(m.chat.id, "✅ So'rovingiz qabul qilindi. Admin tasdiqlaydi.")
    # notify admins
    for a in ADMINS:
        kb = types.InlineKeyboardMarkup()
        kb.add(types.InlineKeyboardButton("✅ Tasdiqlash", callback_data=f"admin_approve_driver_{m.from_user.id}"), types.InlineKeyboardButton("❌ Rad etish", callback_data=f"admin_reject_driver_{m.from_user.id}")) 
        try:
            bot.send_message(a, f"🚘 Yangi haydovchi:\nIsm: {name}\nMashina: {car_number} ({car_model})\nTel: {phone}\nID: {m.from_user.id}", reply_markup=kb)
        except Exception:
            pass

# register group command (run in group by an admin)
@bot.message_handler(commands=['register_group'])
def cmd_register_group(m):
    if m.chat.type not in ['group', 'supergroup', 'channel']:
        bot.reply_to(m, "Iltimos bu buyruqni guruh ichida yozing.")
        return
    if m.from_user.id not in ADMINS:
        bot.reply_to(m, "Faqat bot admini bu guruhni ro'yxatga qo'sha oladi.")
        return
    try:
        add_group(m.chat.id)
        bot.reply_to(m, "✅ Guruh ro'yxatga olindi.")
    except Exception as e:
        bot.reply_to(m, f"Xatolik: {e}")

# admin menu simple commands
@bot.message_handler(func=lambda m: isinstance(m.text, str) and m.text == '📦 Barcha buyurtmalar')
def admin_all_orders(m):
    if m.from_user.id not in ADMINS:
        return
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, user_name, direction, address, time_text, people, phone, status, driver_id FROM orders ORDER BY id DESC")
    rows = cur.fetchall()
    conn.close()
    if not rows:
        bot.send_message(m.chat.id, "📭 Buyurtma yo'q.")
        return
    for r in rows:
        oid = r[0]
        driver_info = f" | Haydovchi ID: {r[8]}" if r[8] else ""
        bot.send_message(m.chat.id, f"#{oid} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]} | {r[6]} | Holat: {r[7]}{driver_info}")

# callback handler
@bot.callback_query_handler(func=lambda c: True)
def all_callbacks(c):
    data = c.data
    user = c.from_user
    if data.startswith('driver_accept_'):
        oid = int(data.split('_')[-1])
        # check driver approved
        conn = get_conn()
        cur = conn.cursor()
        cur.execute('SELECT approved FROM drivers WHERE id=?', (user.id,))
        row = cur.fetchone()
        if not row or row[0] != 1:
            bot.answer_callback_query(c.id, 'Siz tasdiqlanmagan haydovchisiz.')
            conn.close()
            return
        # check if already assigned
        cur.execute('SELECT status FROM orders WHERE id=?', (oid,))
        r = cur.fetchone()
        if not r or r[0] != 'open':
            bot.answer_callback_query(c.id, 'Bu buyurtma allaqachon olingan yoki holati o''zgargan.')
            conn.close()
            return
        # assign
        assign_order(oid, user.id)
        bot.answer_callback_query(c.id, 'Siz buyurtmani qabul qildingiz.')
        order = get_order(oid)
        try:
            bot.send_message(order[1], f'🚗 Sizning buyurtmangiz #{oid} haydovchi tomonidan qabul qilindi. Haydovchi ID: {user.id}')
        except:
            pass
        # notify admins
        cur.execute('SELECT id FROM admins')
        for a in cur.fetchall():
            try:
                bot.send_message(a[0], f'✅ Buyurtma #{oid} haydovchi {user.id} tomonidan qabul qilindi.')
            except:
                pass
        conn.close()
        return
    if data.startswith('driver_reject_'):
        oid = int(data.split('_')[-1])
        record_rejection(oid, user.id)
        bot.answer_callback_query(c.id, 'Siz buyurtmani rad etdiz. Boshqa haydovchilar ko''ra oladi.')
        # notify admins
        conn = get_conn()
        cur = conn.cursor()
        cur.execute('SELECT id FROM admins')
        for a in cur.fetchall():
            try:
                bot.send_message(a[0], f'❌ Haydovchi {user.id} buyurtma #{oid} ni rad etdi.')
            except:
                pass
        conn.close()
        return
    if data.startswith('admin_approve_driver_'):
        did = int(data.split('_')[-1])
        conn = get_conn()
        cur = conn.cursor()
        cur.execute('UPDATE drivers SET approved=1 WHERE id=?', (did,))
        conn.commit()
        conn.close()
        bot.answer_callback_query(c.id, 'Haydovchi tasdiqlandi.')
        try:
            bot.send_message(did, '✅ Siz admin tomonidan tasdiqlandingiz! Endi buyurtmalarni ko''ra olasiz.')
        except:
            pass
        return
    if data.startswith('admin_reject_driver_'):
        did = int(data.split('_')[-1])
        conn = get_conn()
        cur = conn.cursor()
        cur.execute('DELETE FROM drivers WHERE id=?', (did,))
        conn.commit()
        conn.close()
        bot.answer_callback_query(c.id, 'Haydovchi rad etildi va o''chirildi.')
        try:
            bot.send_message(did, '❌ Siz admin tomonidan rad etildingiz.')
        except:
            pass
        return

# run
if __name__ == '__main__':
    print('Bot ishga tushdi...')
    bot.polling(none_stop=True)
