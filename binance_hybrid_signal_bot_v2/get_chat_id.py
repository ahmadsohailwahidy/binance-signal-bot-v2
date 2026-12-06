import os, requests
from dotenv import load_dotenv
load_dotenv()
token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
if not token:
    raise SystemExit("Add TELEGRAM_BOT_TOKEN to .env first.")
print("Open your Telegram bot, press Start, and send /start. Then press Enter here.")
input()
r = requests.get(f"https://api.telegram.org/bot{token}/getUpdates", timeout=20)
r.raise_for_status()
updates = r.json().get("result", [])
chats = {}
for u in updates:
    msg = u.get("message") or u.get("channel_post") or {}
    chat = msg.get("chat", {})
    if chat.get("id") is not None:
        chats[str(chat["id"])] = (chat.get("type"), chat.get("username"), msg.get("text"))
if not chats:
    print("No chat found. Send /start to the bot and run this script again.")
else:
    print("Chat IDs found (copy your own ID into TELEGRAM_CHAT_ID in .env):")
    for chat_id, details in chats.items():
        print(chat_id, details)
