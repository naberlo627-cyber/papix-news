#!/usr/bin/env python3
"""Papix News kisisel bot: /start, /ayarlar, /durum, /sil.

Kullanim:
  export TELEGRAM_BOT_TOKEN="123:ABC..."
  python3 bot.py
"""
import html
import json
import os
import sqlite3
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime

import telegram_yayinla as tg

DB = "papix.db"
ULKE = os.environ.get("PAPIX_ULKE", "tr")
TUMU = "tumu"


def api(token, metod, **veri):
    url = f"https://api.telegram.org/bot{token}/{metod}"
    govde = json.dumps(veri).encode("utf-8")
    req = urllib.request.Request(url, data=govde, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return {"ok": False, "error": e.read().decode("utf-8", "replace")}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def baglan():
    con = sqlite3.connect(DB, timeout=30)
    con.execute("""CREATE TABLE IF NOT EXISTS kullanici(
        id INTEGER PRIMARY KEY, ad TEXT, dil TEXT, katilma TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS tercih(
        id INTEGER PRIMARY KEY, kullanici INTEGER, bolum TEXT, acik INTEGER,
        UNIQUE(kullanici, bolum))""")
    con.commit()
    return con


def bolumler():
    ulkeler = json.loads(open("ulkeler.json", encoding="utf-8").read())
    ulke = next(c for c in ulkeler if c["kod"] == ULKE)
    return [b["ad"] for b in ulke["bolumler"]]


def tercihler(con, kid):
    kayit = {b: 1 for b in bolumler()}
    for bolum, acik in con.execute("SELECT bolum, acik FROM tercih WHERE kullanici=?", (kid,)):
        if bolum in kayit:
            kayit[bolum] = acik
    return kayit


def klavye(con, kid):
    t = tercihler(con, kid)
    satirlar, satir = [], []
    for i, b in enumerate(bolumler()):
        isaret = "✅" if t.get(b) else "⬜"
        satir.append({"text": f"{isaret} {b}", "callback_data": f"t:{i}"})
        if len(satir) == 2:
            satirlar.append(satir)
            satir = []
    if satir:
        satirlar.append(satir)
    satirlar.append([{"text": "Hepsini aç", "callback_data": "hepsi:1"},
                     {"text": "Hepsini kapat", "callback_data": "hepsi:0"}])
    return {"inline_keyboard": satirlar}


def ayar_metni(con, kid):
    t = tercihler(con, kid)
    acik = [b for b in bolumler() if t.get(b)]
    return (f"<b>İlgi alanların</b> ({len(acik)}/{len(bolumler())})\n\n"
            "Her sabah 08:00'de sadece seçtiğin alanlar gelir. "
            "Manşetin de bu alanlardan seçilir.\n\n"
            "Açmak/kapatmak için dokun.")


def main():
    tg.yukle_env()
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        sys.exit("TELEGRAM_BOT_TOKEN yok")
    con = baglan()
    ofset = 0
    print("bot dinliyor…", flush=True)
    while True:
        res = api(token, "getUpdates", offset=ofset, timeout=30,
                  allowed_updates=["message", "callback_query"])
        if not res.get("ok"):
            print("hata:", res, flush=True)
            time.sleep(5)
            continue
        for u in res.get("result", []):
            ofset = u["update_id"] + 1
            if "message" in u:
                mesaj_islem(token, con, u["message"])
            elif "callback_query" in u:
                callback_islem(token, con, u["callback_query"])
        time.sleep(0.3)


def mesaj_islem(token, con, m):
    chat = m.get("chat", {})
    kid = chat.get("id")
    ad = " ".join(x for x in [chat.get("first_name"), chat.get("last_name")] if x) or "arkadaş"
    metin = (m.get("text") or "").strip().lower()
    if not kid:
        return
    con.execute("INSERT OR IGNORE INTO kullanici(id,ad,dil,katilma) VALUES(?,?,?,?)",
                (kid, ad, chat.get("language_code", ""), datetime.now().isoformat(timespec="seconds")))
    con.commit()

    if metin.startswith("/start"):
        api(token, "sendMessage", chat_id=kid, parse_mode="HTML",
            text=(f"Merhaba <b>{html.escape(ad)}</b>.\n\n"
                  "Ben Papix News. Her sabah 08:00'de 12 alandan haber seçip gönderiyorum.\n"
                  "Sen sadece ilgilendiğin alanları seç, gerisini boş ver.\n\n"
                  "Ayarlar için aşağıdaki butona dokun."),
            reply_markup=klavye(con, kid))
    elif metin.startswith("/ayarlar"):
        api(token, "sendMessage", chat_id=kid, parse_mode="HTML",
            text=ayar_metni(con, kid), reply_markup=klavye(con, kid))
    elif metin.startswith("/durum"):
        t = tercihler(con, kid)
        acik = [b for b in bolumler() if t.get(b)]
        api(token, "sendMessage", chat_id=kid, parse_mode="HTML",
            text="<b>Açık alanlar:</b>\n" + "\n".join(f"• {b}" for b in acik) if acik
            else "Hiç alan seçili değil. /ayarlar ile seç.")
    elif metin.startswith("/sil"):
        con.execute("DELETE FROM tercih WHERE kullanici=?", (kid,))
        con.execute("DELETE FROM kullanici WHERE id=?", (kid,))
        con.commit()
        api(token, "sendMessage", chat_id=kid, text="Verilerin silindi. Görüşürüz.")


def callback_islem(token, con, c):
    kid = c.get("from", {}).get("id")
    veri = c.get("data", "")
    mesaj = c.get("message", {})
    if not kid:
        return
    bl = bolumler()
    if veri.startswith("t:"):
        i = int(veri.split(":")[1])
        if 0 <= i < len(bl):
            b = bl[i]
            t = tercihler(con, kid)
            yeni = 0 if t.get(b) else 1
            con.execute("INSERT INTO tercih(kullanici,bolum,acik) VALUES(?,?,?) "
                        "ON CONFLICT(kullanici,bolum) DO UPDATE SET acik=?",
                        (kid, b, yeni, yeni))
            con.commit()
    elif veri.startswith("hepsi:"):
        deger = int(veri.split(":")[1])
        for b in bl:
            con.execute("INSERT INTO tercih(kullanici,bolum,acik) VALUES(?,?,?) "
                        "ON CONFLICT(kullanici,bolum) DO UPDATE SET acik=?",
                        (kid, b, deger, deger))
        con.commit()
    api(token, "answerCallbackQuery", callback_query_id=c["id"])
    try:
        api(token, "editMessageText", chat_id=mesaj["chat"]["id"],
            message_id=mesaj["message_id"], parse_mode="HTML",
            text=ayar_metni(con, kid), reply_markup=klavye(con, kid))
    except Exception:
        pass


if __name__ == "__main__":
    main()
