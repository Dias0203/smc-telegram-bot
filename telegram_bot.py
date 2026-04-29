"""
SMC+Entry → Telegram Bot
========================
Принимает вебхуки от TradingView (из индикатора SMC+Entry)
и отправляет красивые уведомления в Telegram.

Установка:
    pip install flask requests python-dotenv

Запуск:
    python telegram_bot.py

Деплой (бесплатно):
    Railway.app или Render.com
"""

import os
import json
import logging
from datetime import datetime, timezone
from flask import Flask, request, jsonify
import requests
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_TOKEN   = os.getenv("TELEGRAM_TOKEN")    # от @BotFather
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")  # от @userinfobot
WEBHOOK_SECRET   = os.getenv("WEBHOOK_SECRET", "smc_secret_123")

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger(__name__)

app = Flask(__name__)

def send_telegram(text: str):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    r = requests.post(url, json={
        "chat_id":    TELEGRAM_CHAT_ID,
        "text":       text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }, timeout=10)
    r.raise_for_status()
    return r.json()

def format_signal(data: dict) -> str:
    signal   = data.get("signal", "").upper()
    symbol   = data.get("symbol", "???").upper()
    price    = data.get("price", "—")
    sl       = data.get("sl", "—")
    tp1      = data.get("tp1", "—")
    tp2      = data.get("tp2", "—")
    tf       = data.get("timeframe", "—")
    now      = datetime.now(timezone.utc).strftime("%H:%M UTC")

    if signal == "LONG":
        icon   = "🟢"
        action = "📥 <b>LONG — ВХОД</b>"
        rr     = "Risk/Reward: 1:2 / 1:4"
    elif signal == "SHORT":
        icon   = "🔴"
        action = "📤 <b>SHORT — ВХОД</b>"
        rr     = "Risk/Reward: 1:2 / 1:4"
    elif signal == "SL":
        icon   = "🛑"
        action = "⛔ <b>СТОП ЛОСС сработал</b>"
        rr     = ""
    elif signal == "TP1":
        icon   = "✅"
        action = "🎯 <b>TP1 достигнут</b>"
        rr     = ""
    elif signal == "TP2":
        icon   = "🏆"
        action = "🎯🎯 <b>TP2 достигнут</b>"
        rr     = ""
    else:
        icon   = "⚪"
        action = f"<b>{signal}</b>"
        rr     = ""

    msg = f"{icon} <b>SMC+Entry</b> | {symbol} | {tf}\n"
    msg += f"{'─' * 26}\n"
    msg += f"{action}\n"
    msg += f"💵 Цена: <code>{price}</code>\n"

    if signal in ("LONG", "SHORT"):
        msg += f"🛑 SL:  <code>{sl}</code>\n"
        msg += f"🎯 TP1: <code>{tp1}</code>\n"
        msg += f"🎯 TP2: <code>{tp2}</code>\n"
        if rr:
            msg += f"📊 {rr}\n"

    msg += f"{'─' * 26}\n"
    msg += f"🕐 {now} | <b>Bybit</b>"
    return msg

@app.route("/webhook", methods=["POST"])
def webhook():
    secret = request.args.get("secret") or request.headers.get("X-Secret", "")
    if secret != WEBHOOK_SECRET:
        log.warning("⛔ Неверный секрет")
        return jsonify({"error": "Unauthorized"}), 401

    try:
        data = request.get_json() or json.loads(request.data)
    except Exception as e:
        return jsonify({"error": f"Bad JSON: {e}"}), 400

    log.info(f"📩 Сигнал: {data}")

    try:
        msg = format_signal(data)
        send_telegram(msg)
        return jsonify({"ok": True}), 200
    except Exception as e:
        log.error(f"❌ Ошибка: {e}")
        return jsonify({"error": str(e)}), 500

@app.route("/", methods=["GET"])
def health():
    return jsonify({"status": "ok", "bot": "SMC+Entry Bot"}), 200

if __name__ == "__main__":
    log.info("🚀 Бот запущен на порту 5000")
    app.run(host="0.0.0.0", port=5000)
