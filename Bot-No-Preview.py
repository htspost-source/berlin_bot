
import feedparser
from datetime import datetime
import pytz
import requests
import random
import os
import urllib.parse
import time

BOT_TOKEN = "9270231425:AAEOWregbCp7tSq58ad_30ZBxLkzICU2oGs"
CHANNEL = "@nowostiberlinde"
BERLIN_TZ = pytz.timezone("Europe/Berlin")

RSS_SOURCES = {
    "BILD Russian": "https://rsshub.app/telegram/channel/BILD_Russian",
    "DW": "https://rss.dw.com/xml/rss-de-all",
    "rbb24": "https://www.rbb24.de/aktuell/index.xml/feed=rss.xml",
    "Berliner Kurier": "https://www.berliner-kurier.de/feed",
    "Spiegel": "https://www.spiegel.de/schlagzeilen/tops/index.rss",
    "Tagesschau": "https://www.tagesschau.de/xml/rss2"
}

BERLIN_KEYWORDS = ["berlin", "berliner", "brandenburg", "hauptstadt"]
GERMANY_IMPORTANT = ["eilmeldung", "breaking", "bundestag", "bundesregierung", "kanzler", "deutschland", "anschlag", "streik"]

POSTED_FILE = "posted.txt"
posted = set()
if os.path.exists(POSTED_FILE):
    posted = set(open(POSTED_FILE, encoding="utf-8").read().splitlines())

def translate_de_ru(text):
    if not text:
        return ""
    text = text[:500].strip()
    if not text:
        return ""
    # Пробуем MyMemory - бесплатный, без ключа
    try:
        q = urllib.parse.quote(text)
        url = f"https://api.mymemory.translated.net/get?q={q}&langpair=de|ru"
        r = requests.get(url, timeout=15)
        data = r.json()
        translated = data.get("responseData", {}).get("translatedText", "")
        if translated and translated.lower() != text.lower():
            print(f"Перевод OK: {text[:60]} -> {translated[:60]}")
            return translated
    except Exception as e:
        print(f"MyMemory ошибка: {e}")
    # Fallback - пробуем Google Translate через deep_translator
    try:
        from deep_translator import GoogleTranslator
        return GoogleTranslator(source='de', target='ru').translate(text)
    except Exception as e:
        print(f"Google перевод ошибка: {e}")
        return text


def get_full_article(url):
    # Открываем саму новость и берем весь текст, а не только начало из RSS
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=headers, timeout=15)
        if r.status_code != 200:
            return ""
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(r.text, "html.parser")
        # Убираем мусор
        for tag in soup(["script", "style", "nav", "header", "footer", "aside"]):
            tag.decompose()
        paragraphs = []
        for p in soup.find_all("p"):
            t = p.get_text().strip()
            if len(t) > 60:
                paragraphs.append(t)
        full = " ".join(paragraphs)
        # Берем первые 1500 символов - это уже вся новость, а не начало
        return full[:1500]
    except Exception as e:
        print(f"Ошибка чтения полной статьи: {e}")
        return ""

def send_telegram(text):

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = {"chat_id": CHANNEL, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    r = requests.post(url, data=data, timeout=20)
    print(f"Telegram: {r.status_code}")
    return r.status_code == 200

now = datetime.now(BERLIN_TZ)
print(f"Запуск {now}")
if not (6 <= now.hour < 23):
    print("Ночь, выходим")
    exit()

def is_important(text, source_name=""):
    if "Telegram" in source_name:
        return True
    t = text.lower()
    return any(k in t for k in BERLIN_KEYWORDS) or any(k in t for k in GERMANY_IMPORTANT)

sources = list(RSS_SOURCES.items())
random.shuffle(sources)

for name, url in sources:
    try:
        feed = feedparser.parse(url)
        print(f"Проверяю {name}: {len(feed.entries)}")
        for entry in feed.entries[:10]:
            if entry.link in posted:
                continue
            combined = entry.title + " " + getattr(entry, 'summary', '')
            if not is_important(combined, name):
                continue
            print(f"Нашел: {entry.title}")
            title_ru = translate_de_ru(entry.title)
            # Берем ПОЛНЫЙ текст новости по ссылке, а не короткий RSS
            full_text = get_full_article(entry.link)
            if full_text:
                print(f"Взял полный текст: {len(full_text)} символов")
                summary_ru = translate_de_ru(full_text[:1200])
            else:
                summary_ru = translate_de_ru(getattr(entry, 'summary', '')[:400])
            icon = "📍" if any(k in combined.lower() for k in BERLIN_KEYWORDS) else "🇩🇪"
            text = f"{icon} <b>{title_ru}</b>\n\n{summary_ru}...\n\n📰 <i>{name}</i> | <a href='{entry.link}'>Читать полностью</a>\n\n#Берлин #Германия #Новости"
            ok = send_telegram(text)
            if ok:
                print(f"ЗАПОСТИЛ НА РУССКОМ: {title_ru}")
                with open(POSTED_FILE, "a", encoding="utf-8") as f:
                    f.write(entry.link + "\n")
                exit(0)
    except Exception as e:
        print(f"Ошибка {name}: {e}")

print("Новых новостей нет")
