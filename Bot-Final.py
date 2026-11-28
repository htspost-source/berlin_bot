
import feedparser
import time
from datetime import datetime
import pytz
from telegram import Bot
from deep_translator import GoogleTranslator
import random

# ===== НАСТРОЙКИ =====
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

# Ключевые слова для Берлина и важных новостей Германии
BERLIN_KEYWORDS = ["berlin", "berliner", "brandenburg", "hauptstadt", "berlins"]
GERMANY_IMPORTANT = ["eilmeldung", "breaking", "bundestag", "bundesregierung", "kanzler", "deutschland", "wichtig", "anschlag", "streik", "bahn", "polizei"]

bot = Bot(token=BOT_TOKEN)
posted = set()
translator = GoogleTranslator(source='de', target='ru')

def can_post_now():
    now = datetime.now(BERLIN_TZ)
    return 6 <= now.hour < 23

def is_important(text):
    t = text.lower()
    is_berlin = any(k in t for k in BERLIN_KEYWORDS)
    is_germany_important = any(k in t for k in GERMANY_IMPORTANT)
    return is_berlin or is_germany_important

def translate_to_ru(text):
    try:
        # Ограничиваем длину для переводчика
        return translator.translate(text[:400])
    except Exception as e:
        print(f"Ошибка перевода: {e}")
        return text[:400]

print(f"Бот запущен для {CHANNEL}")

while True:
    if not can_post_now():
        print("Ночь в Берлине, сплю...")
        time.sleep(1800)
        continue

    print(f"[{datetime.now(BERLIN_TZ).strftime('%H:%M')}] Проверяю новости...")
    found = False
    for name, url in random.sample(list(RSS_SOURCES.items()), len(RSS_SOURCES)):
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:7]:
                if entry.link in posted:
                    continue
                combined = entry.title + " " + getattr(entry, 'summary', '')
                if not is_important(combined):
                    continue

                title_ru = translate_to_ru(entry.title)
                summary_ru = translate_to_ru(getattr(entry, 'summary', '')[:400])

                # Определяем иконку
                icon = "📍" if any(k in combined.lower() for k in BERLIN_KEYWORDS) else "🇩🇪"

                text = f"{icon} <b>{title_ru}</b>\n\n{summary_ru}...\n\n📰 <i>{name}</i> | <a href='{entry.link}'>Читать полностью</a>\n\n#Берлин #Германия #Новости"

                bot.send_message(chat_id=CHANNEL, text=text, parse_mode="HTML")
                posted.add(entry.link)
                print(f"Запостил: {title_ru}")
                found = True
                time.sleep(90)
                break
            if found:
                break
        except Exception as e:
            print(f"Ошибка {name}: {e}")

    if not found:
        print("Новых важных новостей нет")
    
    print("Жду 30 минут...")
    time.sleep(1800)
