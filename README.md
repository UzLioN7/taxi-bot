# Professional Toshkent-Andijon Taxi Bot (Telebot + SQLite)

## Overview
This project is a professional Telegram Taxi Bot built with `pyTelegramBotAPI` (telebot) and SQLite.
Features:
- Single-route (Toshkent <-> Andijon)
- Passengers send one-message orders (address, people, time, phone)
- Drivers register with car number, model and phone; admins approve drivers
- Orders automatically sent to approved drivers and to registered groups/channels
- Drivers accept/reject orders; status updates and admin notifications
- Multi-admin support

## Quick install (server or Termux)
1. Clone repo or upload files to server.
2. `pip install -r requirements.txt`
3. Edit `config.py` and put TOKEN.
4. `python3 main.py`

## Notes for Render/GitHub deployments
- Ensure bot token in config.py or use environment variables (adapt code).
- If posting to groups/channels, add bot as admin of those groups.
