import pandas as pd
from telegram.ext import Updater, CommandHandler
from apscheduler.schedulers.background import BackgroundScheduler
from pytz import timezone
import warnings
warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")
EXCEL_FILE = "deliveries.xlsx"

# Memory stores
last_statuses = {}   # phone -> last known status
chat_bindings = {}   # chat_id -> phone number


# ---------------- Commands ----------------
def start(update, context):
    update.message.reply_text(
        "👋 Hi! Send /status <your_phone_number> to check your parcel.\n"
        "Example: /status 0123456789"
    )


def status(update, context):
    if len(context.args) == 0:
        update.message.reply_text("❗ Example: /status 0123456789")
        return

    phone = context.args[0].strip()
    try:
        df = pd.read_excel(EXCEL_FILE, dtype=str)
    except Exception as e:
        update.message.reply_text(f"⚠️ Error reading Excel: {e}")
        return

    row = df.loc[df["Client Phone"].astype(str) == phone]

    if row.empty:
        update.message.reply_text("❌ Phone number not found in the delivery list.")
    else:
        chat_id = update.message.chat_id
        chat_bindings[chat_id] = phone  # remember which user asked for which phone

        name = row.iloc[0]["Client Name"]
        delivery_person = row.iloc[0]["Delivery Name"]
        status = row.iloc[0]["Status"]

        update.message.reply_text(
            f"📦 Hello {name}!\n"
            f"Your parcel handled by {delivery_person} is currently:\n"
            f"➡️ {status}"
        )


# ---------------- Auto Checker ----------------
def check_excel_updates(context):
    global last_statuses
    try:
        df = pd.read_excel(EXCEL_FILE, dtype=str)
    except Exception as e:
        print("⚠️ Error reading Excel:", e)
        return

    for _, row in df.iterrows():
        phone = str(row["Client Phone"]).strip()
        status = str(row["Status"]).strip()
        name = row["Client Name"]

        old_status = last_statuses.get(phone)
        last_statuses[phone] = status

        # Notify if status just changed to Delivered
        if old_status != status and status.lower() == "delivered":
            for chat_id, bound_phone in chat_bindings.items():
                if bound_phone == phone:
                    try:
                        context.bot.send_message(
                            chat_id=chat_id,
                            text=f"✅ Hi {name}! Your parcel has been delivered 🎉"
                        )
                    except Exception as e:
                        print("⚠️ Error sending auto message:", e)


# ---------------- Main ----------------
def main():
    updater = Updater("8406053126:AAE6rAKEY6_byofh3rtBW_gxdRsNleloqpo", use_context=True)
    dp = updater.dispatcher

    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(CommandHandler("status", status))

    # Background job to check Excel every 1 minute
    scheduler = BackgroundScheduler(timezone=timezone("Asia/Kuala_Lumpur"))
    scheduler.add_job(lambda: check_excel_updates(updater.job_queue), "interval", minutes=1)
    scheduler.start()

    print("🚀 Bot running...")
    updater.start_polling()
    updater.idle()


if __name__ == "__main__":
    main()
