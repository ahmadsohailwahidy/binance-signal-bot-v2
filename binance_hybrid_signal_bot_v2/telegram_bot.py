import requests
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

class Telegram:
    def __init__(self):
        self.base = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"
        self.offset = None

    def send(self, text):
        if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
            return False
        r = requests.post(self.base + "/sendMessage", json={
            "chat_id": TELEGRAM_CHAT_ID, "text": text, "disable_web_page_preview": True
        }, timeout=15)
        r.raise_for_status()
        return True

    def poll(self, timeout=2):
        if not TELEGRAM_BOT_TOKEN:
            return []
        params = {"timeout": timeout}
        if self.offset is not None:
            params["offset"] = self.offset
        r = requests.get(self.base + "/getUpdates", params=params, timeout=timeout + 10)
        r.raise_for_status()
        updates = r.json().get("result", [])
        if updates:
            self.offset = updates[-1]["update_id"] + 1
        return updates
