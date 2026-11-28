
# Версия для Render Cron Job - делает 1 проверку и выходит
import feedparser
from datetime import datetime
import pytz
from telegram import Bot
from deep_translator import GoogleTranslator
import random
import os

BOT_TOKEN = "9270231425:AAEOWregbCp7tSq58ad_30ZBxLkzICU2oGs"
CHANNEL = "@nowostiberlinde"
BERLIN_TZ = pytz.timezone("Europe/Berlin")

RSS_SOURCES = {
    "BILD": "https://www.bild.de/rssfeeds/vw-alles/vw-alles-16726690,view=rss2.bild.xml",
    "DW": "https://rss.dw.com/xml/rss-de-all",
    "rbb24": "https://www.rbb24.de/aktuell/index.xml/feed=rss.xml",
    "Berliner Kurier": "https://www.berliner-kurier.de/feed",
    "Spiegel": "https://www.spiegel.de/schlagzeilen/tops/index.rss",
    "Tagesschau": "https://www.tagesschau.de/xml/rss2"
}

BERLIN_KEYWORDS = ["berlin", "berliner", "brandenburg", "hauptstadt"]
GERMANY_IMPORTANT = ["eilmeldung", "breaking", "bundestag", "bundesregierung", "kanzler", "deutschland", "anschlag", "streik"]

# Простой файл чтобы не постить дубликаты
POSTED_FILE = "posted.txt"
posted = set()
if os.path.exists(POSTED_FILE):
    posted = set(open(POSTED_FILE, encoding="utf-8").read().splitlines())

bot = Bot(token=BOT_TOKEN)
translator = GoogleTranslator(source='de', target='ru')

now = datetime.now(BERLIN_TZ)
print(f"Запуск в {now} Berlin time")

if not (6 <= now.hour < 23):
    print("Ночь, выходим")
    exit()

def is_important(text):
    t = text.lower()
    return any(k in t for k in BERLIN_KEYWORDS) or any(k in t for k in GERMANY_IMPORTANT)

def tr(text):
    try:
        return translator.translate(text[:400])
    except:
        return text[:400]

# Берем случайный источник каждый запуск, чтобы не спамить
sources = list(RSS_SOURCES.items())
random.shuffle(sources)

for name, url in sources:
    try:
        feed = feedparser.parse(url)
        for entry in feed.entries[:7]:
            if entry.link in posted:
                continue
            combined = entry.title + " " + getattr(entry, 'summary', '')
            if not is_important(combined):
                continue
            title_ru = tr(entry.title)
            summary_ru = tr(getattr(entry, 'summary', '')[:400])
            icon = "📍" if any(k in combined.lower() for k in BERLIN_KEYWORDS) else "🇩🇪"
            text = f"{icon} <b>{title_ru}</b>\n\n{summary_ru}...\n\n📰 <i>{name}</i> | <a href='{entry.link}'>Читать полностью</a>\n\n#Берлин #Германия #Новости"
            bot.send_message(chat_id=CHANNEL, text=text, parse_mode="HTML")
            print(f"Запостил: {title_ru}")
            with open(POSTED_FILE, "a", encoding="utf-8") as f:
                f.write(entry.link + "\n")
            exit(0)  # Запостили 1 новость и выходим
    except Exception as e:
        print(f"Ошибка {name}: {e}")

print("Новых новостей нет")
