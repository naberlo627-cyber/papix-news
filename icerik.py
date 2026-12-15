#!/usr/bin/env python3
"""Haber sayfasindan ozet ve paragraflari ceker (ucretsiz, API yok)."""
import html
import json
import os
import re
import sqlite3
import urllib.request
from datetime import datetime

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"


def _temiz(s):
    s = re.sub(r"<script.*?</script>|<style.*?</style>", " ", s, flags=re.S)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    return re.sub(r"\s+", " ", s).strip()


def cek(link, zaman=12, adet=8):
    req = urllib.request.Request(link, headers={"User-Agent": UA, "Accept-Language": "tr,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=zaman) as r:
        ham = r.read(400_000).decode("utf-8", "replace")
    ozet = ""
    for pat in (r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']+)',
                r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)',
                r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:description'):
        m = re.search(pat, ham)
        if m:
            ozet = html.unescape(m.group(1)).strip()
            break
    COP = ("font boyutu", "güncelleme tarihi", "paylaş", "yazıyı", "haberler",
           "whatsapp", "kopyala", "linkedin", "flipboard", "@", "reklam",
           "çerez", "abone", "bülten", "giriş yap", "copyright", "tüm hakları")
    gorsel = ""
    for pat in (r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)',
                r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image'):
        m = re.search(pat, ham)
        if m:
            gorsel = html.unescape(m.group(1)).strip()
            break
    paragraflar = []
    for p in re.findall(r"<p[^>]*>(.*?)</p>", ham, re.S):
        t = _temiz(p)
        alt = t.lower()
        if len(t) < 100 or t in paragraflar or ozet[:60] in t:
            continue
        if any(c in alt for c in COP):
            continue
        if t.count(".") < 1 or len(t.split()) < 12:
            continue
        paragraflar.append(t)
        if len(paragraflar) >= adet:
            break
    return {"ozet": ozet, "paragraflar": paragraflar, "gorsel": gorsel}


def baglan(db="papix.db"):
    con = sqlite3.connect(db, timeout=30)
    con.execute("""CREATE TABLE IF NOT EXISTS icerik(
        slug TEXT PRIMARY KEY, veri TEXT, eklendi TEXT)""")
    con.commit()
    return con


def zenginlestir(con, paket, sinir=140):
    con.execute("""CREATE TABLE IF NOT EXISTS icerik(
        slug TEXT PRIMARY KEY, veri TEXT, eklendi TEXT)""")
    for b in paket["bolumler"]:
        slug = b["slug"]
        row = con.execute("SELECT veri FROM icerik WHERE slug=?", (slug,)).fetchone()
        if row:
            veri = json.loads(row[0])
        else:
            veri = {"ozet": "", "paragraflar": []}
            linkler = (b.get("linkler") or [b["link"]])[:2]
            for link in linkler:
                try:
                    v = cek(link)
                except Exception:
                    continue
                if v.get("ozet") and len(v["ozet"]) > len(veri["ozet"]):
                    veri["ozet"] = v["ozet"]
                if v.get("gorsel") and not veri.get("gorsel"):
                    veri["gorsel"] = v["gorsel"]
                for p in v.get("paragraflar", []):
                    if not any(p[:60] == x[:60] for x in veri["paragraflar"]):
                        veri["paragraflar"].append(p)
                if len(veri["paragraflar"]) >= 8:
                    break
            veri["paragraflar"] = veri["paragraflar"][:8]
            con.execute("INSERT OR REPLACE INTO icerik(slug,veri,eklendi) VALUES(?,?,?)",
                        (slug, json.dumps(veri, ensure_ascii=False),
                         datetime.now().isoformat(timespec="seconds")))
            con.commit()
        if veri.get("ozet") and len(veri["ozet"]) > len(b.get("ozet") or ""):
            b["ozet"] = veri["ozet"]
        b["paragraflar"] = veri.get("paragraflar") or []
        if not b.get("gorsel") and veri.get("gorsel"):
            b["gorsel"] = veri["gorsel"]
    try:
        import analiz
        analiz.uygula(paket)
    except Exception:
        pass
    try:
        import sosyal
        for b in paket["bolumler"]:
            yorumlar = sosyal.halk(b["baslik"][:80])
            if yorumlar:
                b["halk"] = yorumlar
                b["halk_ozet"] = sosyal.ozetle(yorumlar, b["baslik"])
    except Exception:
        pass
    try:
        import ai
        sinir = int(os.environ.get("AI_LIMIT", "15"))
        sayi = 0
        bos = 0
        for b in paket["bolumler"]:
            if sinir and sayi >= sinir:
                break
            metin = ai.yaz(con, b)
            if metin:
                sayi += 1
                bos = 0
            else:
                bos += 1
                if bos >= 3:
                    print("ai: kota bitti, kaynak ozeti kullanilacak")
                    break
            if metin:
                b["ai_metin"] = metin
    except Exception as e:
        print(f"ai atlandi: {e}")
    return paket


def trendler(geo="TR", adet=12):
    """Google Trends gunluk aramalar (ucretsiz, anahtarsiz)."""
    url = f"https://trends.google.com/trending/rss?geo={geo}"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=12) as r:
        ham = r.read().decode("utf-8", "replace")
    out = []
    for m in re.finditer(r"<item>(.*?)</item>", ham, re.S):
        blok = m.group(1)
        t = re.search(r"<title>(.*?)</title>", blok, re.S)
        if not t:
            continue
        ad = html.unescape(re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", t.group(1))).strip()
        if ad and ad not in out:
            out.append(ad)
        if len(out) >= adet:
            break
    return out
