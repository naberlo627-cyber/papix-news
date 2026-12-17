#!/usr/bin/env python3
"""Papix News — kalici sistem.

* her 10 dakikada tum kaynaklari tarar, yeni haberleri veritabanina yazar
* her gun 08:00'de 10 haberi secer, bulteni olusturur ve Telegram'a gonderir

Kullanim:
  python3 sistem.py            # servis
  python3 sistem.py --bir-kez  # tek tarama
  python3 sistem.py --yayinla  # hemen bulten
  python3 sistem.py --durum    # ozet
"""
import argparse
import hashlib
import json
import os
import signal
import sqlite3
import sys
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import telegram_yayinla as tg
import topla as T

DB = "papix.db"
LOG = "logs/sistem.log"
TARAMA_DK = 10
YAYIN_SAAT = 8
HABER_SAYISI = None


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
        ulke TEXT, kategori TEXT, kaynak TEXT, baslik TEXT, ozet TEXT, link TEXT,
        tarih TEXT, eklendi TEXT, gorsel TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS yayin(
        id INTEGER PRIMARY KEY, ulke TEXT, gun TEXT, adet INTEGER, eklendi TEXT)""")
    kolonlar = [r[1] for r in con.execute("PRAGMA table_info(haber)")]
    if "kategori" not in kolonlar:
        con.execute("ALTER TABLE haber ADD COLUMN kategori TEXT DEFAULT ''")
    if "gorsel" not in kolonlar:
        con.execute("ALTER TABLE haber ADD COLUMN gorsel TEXT DEFAULT ''")
    con.execute("CREATE INDEX IF NOT EXISTS ix_haber_ulke ON haber(ulke, tarih)")
    return con


def ulkeler():
    return json.loads(open("ulkeler.json", encoding="utf-8").read())


def tara(con, ulke):
    yeni = 0
    for kod, ad, k in T.kaynak_listesi(ulke):
        onceki = yeni
        try:
            kayitlar = T.oku(k["ad"], T.indir(k["url"]))
        except Exception as e:
            log(f"  {k['ad']}: HATA {e}")
            continue
        for h in kayitlar:
            hh = hashlib.sha1((h["link"] or h["baslik"]).encode()).hexdigest()
            cur = con.execute(
                "INSERT OR IGNORE INTO haber(hash,ulke,kategori,kaynak,baslik,ozet,link,tarih,eklendi,gorsel)"
                " VALUES(?,?,?,?,?,?,?,?,?,?)",
                (hh, ulke["kod"], kod, k["ad"], h["baslik"], h["ozet"], h["link"],
                 h["tarih"].isoformat() if h["tarih"] else "",
                 datetime.now().isoformat(timespec="seconds"), h.get("gorsel", "")),
            )
            yeni += cur.rowcount
            if h.get("gorsel"):
                con.execute("UPDATE haber SET gorsel=? WHERE hash=? AND (gorsel IS NULL OR gorsel='')",
                            (h["gorsel"], hh))
        log(f"  {ad:<12} {k['ad']:<16} {len(kayitlar):>3} kayıt, {yeni - onceki} yeni")
    con.commit()
    return yeni


def _oku(con, ulke, bas, bit=None):
    sql = ("SELECT kategori,kaynak,baslik,ozet,link,"
           "CASE WHEN tarih='' THEN eklendi ELSE tarih END, gorsel "
           "FROM haber WHERE ulke=? AND (tarih='' OR tarih>=?)")
    p = [ulke["kod"], bas.astimezone(timezone.utc).isoformat()]
    if bit:
        sql += " AND tarih<=?"
        p.append(bit.astimezone(timezone.utc).isoformat())
    adlar = {k["kod"]: k["ad"] for k in ulke["kategoriler"]}
    agirlik = {k["kod"]: k.get("agirlik", 0) for k in ulke["kategoriler"]}
    filtre = {k["kod"]: k.get("filtre") for k in ulke["kategoriler"]}
    out = []
    for r in con.execute(sql, p).fetchall():
        t = None
        if r[5]:
            try:
                t = datetime.fromisoformat(r[5])
                if t.tzinfo is None:
                    t = t.replace(tzinfo=timezone.utc)
            except ValueError:
                t = None
        out.append({"kategori": r[0], "kategori_ad": adlar.get(r[0], ""),
                    "agirlik": agirlik.get(r[0], 0), "filtre": filtre.get(r[0]),
                    "kaynak": r[1], "baslik": r[2], "ozet": r[3], "link": r[4], "tarih": t,
                    "gorsel": r[6] or ""})
    return out


def sec(con, ulke, limit=None, dilim=None, gun=None):
    if dilim:
        bas, bit = T.pencere_dilim(ulke, dilim, gun)
        return T.sec(_oku(con, ulke, bas, bit), ulke, limit, bas, bit)
    bas, bit = T.pencere(ulke, "gece")
    return T.sec(_oku(con, ulke, datetime.now(timezone.utc) - timedelta(hours=36)),
                 ulke, limit, bas, bit)


def yayinla(con, ulke, gonder=True, dilim=None, gun=None):
    secilen = sec(con, ulke, dilim=dilim, gun=gun)
    T.gorsel_tamamla(secilen)
    if not secilen:
        log(f"{ulke['kod']}: yayınlanacak haber yok")
        return False
    metin = T.bulten_metni(secilen, ulke)
    os.makedirs("out", exist_ok=True)
    etiket = f"-{dilim}" if dilim else ""
    gun_kisa = (T.pencere_dilim(ulke, dilim, gun)[0].astimezone(
        __import__("zoneinfo").ZoneInfo(ulke.get("saat_dilimi", "Europe/Istanbul"))).date().isoformat()
        if dilim else f"{datetime.now():%Y-%m-%d}")
    dosya = f"out/bulten-{gun_kisa}{etiket}-{ulke['kod']}.txt"
    open(dosya, "w", encoding="utf-8").write(metin)
    log(f"{ulke['kod']}: bülten yazıldı ({len(secilen)} haber) → {dosya}")

    tz = __import__("zoneinfo").ZoneInfo(ulke.get("saat_dilimi", "Europe/Istanbul"))
    gun = (T.pencere_dilim(ulke, dilim, gun)[0].astimezone(tz).date().isoformat()
           if dilim else datetime.now().date().isoformat())
    paket = {
        "ulke": ulke["kod"],
        "gun": gun,
        "dilim": dilim or "",
        "yol": f"{gun}-{dilim}" if dilim else gun,
        "bolumler": [
            {"bolum": h.get("bolum", ""), "kategori_ad": h.get("kategori_ad", ""),
             "baslik": h["baslik"], "ozet": h["ozet"], "gorsel": h.get("gorsel", ""),
             "link": h["link"], "kaynak": h["kaynak"], "puan": round(T.puan(h), 2),
             "slug": h.get("slug") or T.slug(h["link"]),
             "kaynaklar": h.get("kaynaklar") or [h["kaynak"]],
             "linkler": h.get("linkler") or [h["link"]],
             "kaynak_ozetleri": h.get("kaynak_ozetleri") or [],
             "paragraflar": []}
            for h in secilen
        ],
    }
    try:
        import icerik
        icerik.zenginlestir(con, paket)
        paket["trendler"] = icerik.trendler(ulke.get("trend_geo", "TR"))
    except Exception as e:
        log(f"{ulke['kod']}: içerik zenginleştirilemedi: {e}")
    json.dump(paket, open(f"out/bolumler-{paket['yol']}-{ulke['kod']}.json", "w",
                          encoding="utf-8"), ensure_ascii=False)
    try:
        import sayfa_bulten
        sayfa_bulten.yaz(ulke["kod"], paket["gun"], dilim)
    except Exception as e:
        log(f"{ulke['kod']}: sayfa yazılamadı: {e}")

    chat = (os.environ.get(f"TELEGRAM_CHAT_ID_{ulke['kod'].upper()}")
            or os.environ.get("TELEGRAM_CHAT_ID"))
    if gonder and os.environ.get("TELEGRAM_BOT_TOKEN") and chat:
        token = os.environ["TELEGRAM_BOT_TOKEN"]
        gonderim = [tg.send(token, chat, p) for p in tg.chunk(metin)]
        for res in gonderim:
            if not res.get("ok"):
                log(f"{ulke['kod']}: TELEGRAM HATASI {res}")
                return False
        log(f"{ulke['kod']}: Telegram'a gönderildi")
    con.execute("INSERT INTO yayin(ulke,gun,adet,eklendi) VALUES(?,?,?,?)",
                (ulke["kod"], datetime.now().date().isoformat(), len(secilen),
                 datetime.now().isoformat(timespec="seconds")))
    con.commit()
    return True


def aktif_dilim():
    tz = __import__("zoneinfo").ZoneInfo("Europe/Istanbul")
    n = datetime.now(tz)
    for d in ("24", "19", "12", "08"):
        saat = 0 if d == "24" else int(d)
        if n.hour >= saat and (d != "24" or n.hour < 8 or n.hour >= 19):
            return d
    return "24"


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
    ap.add_argument("--dilim", choices=["08", "12", "19", "24"], default=None)
    ap.add_argument("--gun", default=None)
    ap.add_argument("--sessiz", action="store_true",
                    help="Telegram'a gonderme, sadece sayfa uret")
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
            yayinla(con, u, gonder=not a.sessiz, dilim=a.dilim, gun=a.gun)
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
                yayinla(con, u, dilim=aktif_dilim())
            sonraki = sonraki_yayin()
            log(f"sonraki yayın: {sonraki:%Y-%m-%d %H:%M}")
        time.sleep(30)


if __name__ == "__main__":
    main()
