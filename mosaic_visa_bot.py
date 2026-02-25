#!/usr/bin/env python3
"""
Mosaic Visa Appointment Monitor Bot
Monitors appointment availability for Algiers and Oran centers
and sends alerts via Telegram (private + group).
"""

import asyncio
import logging
import re
import json
import os
from datetime import datetime

import requests
from telegram import Bot, Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

# Configuration - Use environment variables for security
BOT_TOKEN = os.environ.get("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
PRIVATE_CHAT_ID = int(os.environ.get("PRIVATE_CHAT_ID", "0"))
GROUP_CHAT_ID = int(os.environ.get("GROUP_CHAT_ID", "0"))
CHECK_INTERVAL = int(os.environ.get("CHECK_INTERVAL", "120"))  # seconds

# Build alert list based on what's configured
ALERT_CHAT_IDS = []
if PRIVATE_CHAT_ID:
    ALERT_CHAT_IDS.append(PRIVATE_CHAT_ID)
if GROUP_CHAT_ID:
    ALERT_CHAT_IDS.append(GROUP_CHAT_ID)

CENTERS = {
    "7": {"name": "Algiers", "name_ar": "الجزائر العاصمة", "url": "https://appointment.mosaicvisa.com/calendar/7"},
    "9": {"name": "Oran", "name_ar": "وهران", "url": "https://appointment.mosaicvisa.com/calendar/9"},
}

# State tracking
last_available = {}
last_alerted = {}

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

STATE_FILE = "bot_state.json"


def load_state():
    global last_available, last_alerted
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, 'r') as f:
                state = json.load(f)
                last_available = state.get("last_available", {})
                last_alerted = state.get("last_alerted", {})
        except:
            pass


def save_state():
    with open(STATE_FILE, 'w') as f:
        json.dump({"last_available": last_available, "last_alerted": last_alerted}, f)


def check_appointments(center_id):
    """Scrape the appointment page and return available dates with slot counts."""
    center = CENTERS[center_id]
    url = center["url"]

    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        html = response.text
    except Exception as e:
        logger.error(f"Error fetching {url}: {e}")
        return []

    available = []

    pattern = re.compile(
        r'<tr\s+'
        r'data-date-formatted="([^"]*)"\s+'
        r'data-date="([^"]*)"\s+'
        r'data-remaining="([^"]*)"\s+'
        r'class="calendar-dates"[^>]*>'
        r'<td><strong>([^<]+)</strong></td>'
        r'<td>(.*?)</td></tr>',
        re.DOTALL
    )

    matches = pattern.findall(html)

    for date_formatted, date_iso, remaining_str, label, info in matches:
        try:
            remaining = int(remaining_str)
        except ValueError:
            remaining = 0

        if remaining > 0 and date_formatted:
            available.append({
                "date_formatted": date_formatted,
                "date_iso": date_iso,
                "remaining": remaining,
                "label": label.strip()
            })

    return available


def format_alert_message(center_id, available_dates):
    """Format the alert message in Arabic matching the Slotifly style."""
    center = CENTERS[center_id]

    msg = f"🚨 مواعيد متوفرة في {center['name']} 🇩🇿\n\n"

    for slot in available_dates:
        msg += f"📅 التاريخ: {slot['date_formatted']}  <-  المواعيد: {slot['remaining']}\n"

    msg += f"\n🔗 اضغط هنا للحجز الآن\n{center['url']}"

    return msg


def format_no_appointments_message():
    """Format message when no appointments are available."""
    msg = "❌ لا توجد مواعيد متوفرة حالياً\n\n"

    for cid, center in CENTERS.items():
        msg += f"🏢 {center['name']} ({center['name_ar']}): لا مواعيد\n"

    if last_available:
        msg += "\n📊 آخر توفر للمواعيد:\n"
        for cid, timestamp in last_available.items():
            if cid in CENTERS:
                msg += f"  🏢 {CENTERS[cid]['name']}: {timestamp}\n"
    else:
        msg += "\n📊 لم يتم رصد أي مواعيد متوفرة بعد\n"

    return msg


def check_all_centers():
    """Check all centers and return results."""
    results = {}
    for center_id in CENTERS:
        available = check_appointments(center_id)
        results[center_id] = available

        if available:
            last_available[center_id] = datetime.now().strftime("%d.%m.%Y %H:%M")
            save_state()

        logger.info(f"Center {CENTERS[center_id]['name']}: {len(available)} dates with available slots")
        for slot in available:
            logger.info(f"  {slot['date_formatted']}: {slot['remaining']} slots")

    return results


# --- Telegram Bot Handlers ---

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command - show menu buttons."""
    keyboard = [
        [InlineKeyboardButton("🔍 فحص المواعيد", callback_data="check_now")],
        [InlineKeyboardButton("📊 آخر توفر للمواعيد", callback_data="last_available")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        "🔔 مرحباً! أنا بوت مراقبة مواعيد فيزا تركيا 🇹🇷\n\n"
        "🏢 مركز الجزائر العاصمة\n"
        "🏢 مركز وهران\n\n"
        "سأرسل تنبيهات فور توفر المواعيد.\n"
        "اختر من القائمة:",
        reply_markup=reply_markup
    )


async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle button presses."""
    query = update.callback_query
    await query.answer()

    if query.data == "check_now":
        await query.edit_message_text("⏳ جاري فحص المواعيد...")

        results = check_all_centers()

        has_available = False
        for center_id, available in results.items():
            if available:
                has_available = True
                msg = format_alert_message(center_id, available)
                await context.bot.send_message(chat_id=query.message.chat_id, text=msg)

        if not has_available:
            msg = format_no_appointments_message()
            await context.bot.send_message(chat_id=query.message.chat_id, text=msg)

        # Show menu again
        keyboard = [
            [InlineKeyboardButton("🔍 فحص المواعيد", callback_data="check_now")],
            [InlineKeyboardButton("📊 آخر توفر للمواعيد", callback_data="last_available")],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await context.bot.send_message(
            chat_id=query.message.chat_id,
            text="اختر من القائمة:",
            reply_markup=reply_markup
        )

    elif query.data == "last_available":
        if last_available:
            msg = "📊 آخر توفر للمواعيد:\n\n"
            for cid, timestamp in last_available.items():
                if cid in CENTERS:
                    msg += f"🏢 {CENTERS[cid]['name']} ({CENTERS[cid]['name_ar']}): {timestamp}\n"
        else:
            msg = "📊 لم يتم رصد أي مواعيد متوفرة بعد منذ تشغيل البوت"

        keyboard = [
            [InlineKeyboardButton("🔍 فحص المواعيد", callback_data="check_now")],
            [InlineKeyboardButton("📊 آخر توفر للمواعيد", callback_data="last_available")],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(text=msg, reply_markup=reply_markup)


async def auto_monitor(context: ContextTypes.DEFAULT_TYPE):
    """Automatic monitoring - runs every CHECK_INTERVAL seconds."""
    logger.info("🔄 Auto-checking appointments...")

    results = check_all_centers()

    for center_id, available in results.items():
        if available:
            alert_key = f"{center_id}:" + ",".join([f"{s['date_formatted']}={s['remaining']}" for s in available])

            if last_alerted.get(center_id) != alert_key:
                msg = format_alert_message(center_id, available)
                for chat_id in ALERT_CHAT_IDS:
                    try:
                        await context.bot.send_message(chat_id=chat_id, text=msg)
                        logger.info(f"✅ Alert sent to {chat_id} for {CENTERS[center_id]['name']}")
                    except Exception as e:
                        logger.error(f"Error sending alert to {chat_id}: {e}")

                last_alerted[center_id] = alert_key
                save_state()
            else:
                logger.info(f"ℹ️ Same availability for {CENTERS[center_id]['name']}, skipping alert")
        else:
            if center_id in last_alerted:
                del last_alerted[center_id]
                save_state()


def main():
    """Start the bot."""
    load_state()

    logger.info("🚀 Starting Mosaic Visa Monitor Bot...")

    application = Application.builder().token(BOT_TOKEN).build()

    # Add handlers
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CallbackQueryHandler(button_callback))

    # Set up automatic monitoring job
    job_queue = application.job_queue
    job_queue.run_repeating(auto_monitor, interval=CHECK_INTERVAL, first=10)

    logger.info(f"✅ Bot started! Monitoring every {CHECK_INTERVAL} seconds")
    logger.info(f"📨 Alerts will be sent to: {ALERT_CHAT_IDS}")

    # Run the bot
    application.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
