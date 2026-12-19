import asyncio
import os
from datetime import datetime

import requests
from bs4 import BeautifulSoup
from telegram import Bot

try:
    import config
except ModuleNotFoundError as exc:
    if exc.name != "config":
        raise
    config = None

TOKEN = os.getenv("BOT_TOKEN") or getattr(config, "TOKEN", "")
CHANNEL = os.getenv("CHANNEL_ID") or getattr(config, "CHANNEL", "")

bot = Bot(token=TOKEN)

sent_posts = set()
first_run = True
status_counter = 0


async def send_pdf(title, pdf_url):
    try:
        r = requests.get(
            pdf_url,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=60
        )
        r.raise_for_status()

        with open("latest.pdf", "wb") as f:
            f.write(r.content)

        with open("latest.pdf", "rb") as pdf:
            await bot.send_document(
                chat_id=CHANNEL,
                document=pdf,
                caption=f"🔥 NEW RPSC UPDATE\n\n📌 {title}"
            )

        print("SENT:", title)

    except Exception as e:
        print("Telegram Error:", e)


async def send_status():
    try:
        now = datetime.now().strftime("%I:%M %p")

        await bot.send_message(
            chat_id=CHANNEL,
            text=f"""🤖 Bot Active

⏰ Last Check: {now}

✅ Sab kuch sahi chal raha hai
❌ Koi nayi RPSC PDF nahi mili"""
        )

    except Exception as e:
        print("Status Error:", e)


async def check_rpsc():
    global first_run, status_counter

    try:
        url = "https://rpsc.rajasthan.gov.in"

        r = requests.get(
            url,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=30
        )
        r.raise_for_status()

        soup = BeautifulSoup(r.text, "html.parser")
        current_posts = []

        for a in soup.find_all("a"):
            title = a.get_text(strip=True)
            link = a.get("href", "")

            if len(title) < 10:
                continue

            if "Static/" not in link:
                continue

            pdf_url = "https://rpsc.rajasthan.gov.in/" + link.lstrip("/")
            current_posts.append((title, pdf_url))

        print("Found:", len(current_posts), "PDF links")

        if first_run:
            for title, pdf_url in current_posts:
                sent_posts.add(pdf_url)

            first_run = False
            print("First scan completed.")
            return

        found_new = False

        for title, pdf_url in current_posts:
            if pdf_url in sent_posts:
                continue

            sent_posts.add(pdf_url)
            found_new = True
            await send_pdf(title, pdf_url)
            await asyncio.sleep(5)

        status_counter += 1
        if not found_new and status_counter >= 288:
            await send_status()
            status_counter = 0

    except Exception as e:
        print("RPSC Error:", e)


async def main():
    print("RPSC PDF Bot Started")

    while True:
        await check_rpsc()
        print("Waiting 5 minutes...")
        await asyncio.sleep(300)


if __name__ == "__main__":
    asyncio.run(main())
