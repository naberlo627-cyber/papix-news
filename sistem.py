#!/usr/bin/env python3
"""Papix News — kalici sistem.

Surekli calisir:
  * her 10 dakikada tum kaynaklari tarar, yeni haberleri veritabanina yazar
  * her gun 08:00'de bulteni olusturur ve Telegram'a gonderir

Kullanim:
  python3 sistem.py            # servis olarak calisir
  python3 sistem.py --bir-kez  # tek tarama yapip cikar
  python3 sistem.py --yayinla  # hemen bulten olustur + gonder
  python3 sistem.py --durum    # veritabani ozeti
"""
import argparse
import urllib.parse
import hashlib
import html
import json
import os
import signal
import sqlite3
import sys
import time
from datetime import datetime, timedelta

import telegram_yayinla as tg
import topla as T

DB = "papix.db"
LOG = "logs/sistem.log"
TARAMA_DK = 10
YAYIN_SAAT = 8


def log(msg):
    satir = f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {msg}"
    print(satir, flush=True)
    os.makedirs("logs", exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(satir + "\n")


def baglan():
    con = sqlite3.connect(DB, timeout=30)
    con.execute("""CREATE TABLE IF NOT EXISTS haber(
        id INTEGER PRIMARY KEY,
        hash TEXT UNIQUE,
        ulke TEXT, kaynak TEXT, baslik TEXT, ozet TEXT, link TEXT,
        tarih TEXT, eklendi TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS yayin(
        id INTEGER PRIMARY KEY, ulke TEXT, gun TEXT, adet INTEGER, eklendi TEXT)""")
    con.execute("CREATE INDEX IF NOT EXISTS ix_haber_ulke ON haber(ulke, tarih)")
    return con


def ulkeler():
    return json.loads(open("ulkeler.json", encoding="utf-8").read())


def tara(con, ulke):
    yeni = 0
    for k in ulke["kaynaklar"]:
        onceki = yeni
        try:
            kayitlar = T.oku(k["ad"], T.indir(k["url"]))
        except Exception as e:
            log(f"  {k['ad']}: HATA {e}")
            continue
        for h in kayitlar:
            hh = hashlib.sha1((h["link"] or h["baslik"]).encode()).hexdigest()
            cur = con.execute(
                "INSERT OR IGNORE INTO haber(hash,ulke,kaynak,baslik,ozet,link,tarih,eklendi)"
                " VALUES(?,?,?,?,?,?,?,?)",
                (hh, ulke["kod"], k["ad"], h["baslik"], h["ozet"], h["link"],
                 h["tarih"].isoformat() if h["tarih"] else "",
                 datetime.now().isoformat(timespec="seconds")),
            )
            yeni += cur.rowcount
        log(f"  {k['ad']}: {len(kayitlar)} kayıt, {yeni - onceki} yeni")
    con.commit()
    return yeni


def sec(con, ulke, limit=5, saat=24):
    esik = (datetime.now() - timedelta(hours=saat)).isoformat()
    rows = con.execute(
        "SELECT kaynak,baslik,ozet,link,tarih FROM haber"
        " WHERE ulke=? AND (tarih='' OR tarih>=?) ORDER BY tarih DESC",
        (ulke["kod"], esik),
    ).fetchall()
    izinli = {T.kok_alan(urllib.parse.urlparse(k["url"]).hostname) for k in ulke["kaynaklar"]}
    adaylar = [
        {"kaynak": r[0], "baslik": r[1], "ozet": r[2], "link": r[3]}
        for r in rows
        if T.ilgili({"baslik": r[1], "ozet": r[2]}) and T.link_gecerli(r[3], izinli)
    ]
    tekil = []
    for h in adaylar:
        if not any(T.benzer(h["baslik"], t["baslik"]) for t in tekil):
            tekil.append(h)
    secilen, sayac = [], {}
    for h in tekil:
        if sayac.get(h["kaynak"], 0) >= 2:
            continue
        secilen.append(h)
        sayac[h["kaynak"]] = sayac.get(h["kaynak"], 0) + 1
        if len(secilen) >= limit:
            break
    return secilen


def bulten_metni(secilen):
    aylar = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
             "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
    n = datetime.now()
    satirlar = [f"<b>Günaydın. {n.day} {aylar[n.month-1]} — {len(secilen)} gelişme</b>", ""]
    for i, h in enumerate(secilen, 1):
        satirlar.append(f"<b>{i}. {T.kacis(h['baslik'])}</b>")
        if h["ozet"]:
            satirlar.append(T.kacis(T.kisalt(h["ozet"])))
        satirlar.append(f'<a href="{html.escape(h["link"], quote=True)}">Kaynak: {T.kacis(h["kaynak"])}</a>')
        satirlar.append("")
    satirlar.append("<i>Papix News · her sabah 08:00</i>")
    return "\n".join(satirlar)


def yayinla(con, ulke, gonder=True):
    secilen = sec(con, ulke)
    if not secilen:
        log(f"{ulke['kod']}: yayınlanacak haber yok")
        return False
    metin = bulten_metni(secilen)
    os.makedirs("out", exist_ok=True)
    dosya = f"out/bulten-{datetime.now():%Y-%m-%d}-{ulke['kod']}.txt"
    open(dosya, "w", encoding="utf-8").write(metin)
    log(f"{ulke['kod']}: bülten yazıldı ({len(secilen)} haber) → {dosya}")

    chat = (os.environ.get(f"TELEGRAM_CHAT_ID_{ulke['kod'].upper()}")
            or os.environ.get("TELEGRAM_CHAT_ID"))
    if gonder and os.environ.get("TELEGRAM_BOT_TOKEN") and chat:
        for parca in tg.chunk(metin):
            res = tg.send(os.environ["TELEGRAM_BOT_TOKEN"], chat, parca)
            if not res.get("ok"):
                log(f"{ulke['kod']}: TELEGRAM HATASI {res}")
                return False
        log(f"{ulke['kod']}: Telegram'a gönderildi")
    con.execute("INSERT INTO yayin(ulke,gun,adet,eklendi) VALUES(?,?,?,?)",
                (ulke["kod"], datetime.now().date().isoformat(), len(secilen),
                 datetime.now().isoformat(timespec="seconds")))
    con.commit()
    return True


def sonraki_yayin():
    n = datetime.now()
    t = n.replace(hour=YAYIN_SAAT, minute=0, second=0, microsecond=0)
    if t <= n:
        t += timedelta(days=1)
    return t


def durum(con):
    for u in ulkeler():
        toplam = con.execute("SELECT COUNT(*) FROM haber WHERE ulke=?", (u["kod"],)).fetchone()[0]
        bugun = con.execute("SELECT COUNT(*) FROM haber WHERE ulke=? AND eklendi>=?",
                            (u["kod"], datetime.now().date().isoformat())).fetchone()[0]
        yayin = con.execute("SELECT COUNT(*) FROM yayin WHERE ulke=?", (u["kod"],)).fetchone()[0]
        print(f"{u['kod']}: {toplam} haber ({bugun} bugün), {yayin} yayın")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bir-kez", action="store_true")
    ap.add_argument("--yayinla", action="store_true")
    ap.add_argument("--durum", action="store_true")
    a = ap.parse_args()

    tg.yukle_env()
    con = baglan()
    if a.durum:
        durum(con)
        return

    if a.bir_kez:
        for u in ulkeler():
            log(f"tarama: {u['kod']}")
            tara(con, u)
        return

    if a.yayinla:
        for u in ulkeler():
            yayinla(con, u)
        return

    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    log("sistem başladı")
    sonraki_tarama = datetime.now()
    sonraki = sonraki_yayin()
    log(f"sonraki yayın: {sonraki:%Y-%m-%d %H:%M}")

    while True:
        n = datetime.now()
        if n >= sonraki_tarama:
            for u in ulkeler():
                log(f"tarama: {u['kod']}")
                tara(con, u)
            sonraki_tarama = n + timedelta(minutes=TARAMA_DK)
        if n >= sonraki:
            for u in ulkeler():
                yayinla(con, u)
            sonraki = sonraki_yayin()
            log(f"sonraki yayın: {sonraki:%Y-%m-%d %H:%M}")
        time.sleep(30)


if __name__ == "__main__":
    main()
