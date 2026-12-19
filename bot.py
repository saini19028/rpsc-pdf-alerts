import asyncio
import os
from datetime import datetime
from urllib.parse import urljoin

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
URL = "https://rpsc.rajasthan.gov.in/"
sent_posts = set()
first_run = True
status_counter = 0


async def send_pdf(bot, title, pdf_url):
    try:
        r = await asyncio.to_thread(requests.get, pdf_url, timeout=60)
        r.raise_for_status()
        if b"%PDF-" not in r.content[:1024]:
            raise ValueError("Expected a PDF")
        await bot.send_document(chat_id=CHANNEL, document=r.content,
                                filename="latest.pdf", caption=f"🔥 NEW RPSC UPDATE\n\n📌 {title}"[:1024])
        print("SENT:", title, flush=True)
        return True
    except Exception as exc:
        print("PDF delivery error:", type(exc).__name__, flush=True)
        return False


async def send_status(bot):
    now = datetime.now().strftime("%I:%M %p")
    await bot.send_message(chat_id=CHANNEL, text=f"""🤖 Bot Active

⏰ Last Check: {now}

✅ Sab kuch sahi chal raha hai
❌ Koi nayi RPSC PDF nahi mili""")


async def check_rpsc(bot):
    global first_run, status_counter
    r = await asyncio.to_thread(requests.get, URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    r.raise_for_status()
    soup = BeautifulSoup(r.content, "html.parser")
    current_posts = []
    for a in soup.find_all("a", href=True):
        title = a.get_text(" ", strip=True)
        link = a["href"]
        if len(title) >= 10 and "static/" in link.lower():
            current_posts.append((title, urljoin(r.url, link)))
    if not current_posts:
        print("No RPSC Static links found. Retrying next scan.", flush=True)
        return
    if first_run:
        sent_posts.update(link for _, link in current_posts)
        first_run = False
        print("First scan completed.", len(sent_posts), "existing links skipped.", flush=True)
        return
    found_new = False
    for title, link in current_posts:
        if link not in sent_posts:
            found_new = True
            if await send_pdf(bot, title, link):
                sent_posts.add(link)
            await asyncio.sleep(5)
    status_counter += 1
    if not found_new and status_counter >= 288:
        await send_status(bot)
        status_counter = 0


async def main():
    if not TOKEN or not CHANNEL:
        raise RuntimeError("Set BOT_TOKEN and CHANNEL_ID, or TOKEN and CHANNEL in local config.py.")
    async with Bot(token=TOKEN) as bot:
        print("RPSC PDF Bot Started", flush=True)
        while True:
            try:
                await check_rpsc(bot)
            except Exception as exc:
                print("RPSC Error:", type(exc).__name__, flush=True)
            await asyncio.sleep(300)


if __name__ == "__main__":
    asyncio.run(main())
