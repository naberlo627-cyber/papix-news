#!/usr/bin/env python3
"""Haber sayfasindan ozet ve paragraflari ceker (ucretsiz, API yok)."""
import html
import json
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


def cek(link, zaman=12):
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
        if len(paragraflar) >= 4:
            break
    return {"ozet": ozet, "paragraflar": paragraflar}


def baglan(db="papix.db"):
    con = sqlite3.connect(db, timeout=30)
    con.execute("""CREATE TABLE IF NOT EXISTS icerik(
        slug TEXT PRIMARY KEY, veri TEXT, eklendi TEXT)""")
    con.commit()
    return con


def zenginlestir(con, paket, sinir=140):
    for b in paket["bolumler"]:
        slug = b["slug"]
        row = con.execute("SELECT veri FROM icerik WHERE slug=?", (slug,)).fetchone()
        if row:
            veri = json.loads(row[0])
        elif len(b.get("ozet") or "") < sinir or not b.get("paragraflar"):
            try:
                veri = cek(b["link"])
            except Exception:
                veri = {"ozet": "", "paragraflar": []}
            con.execute("INSERT OR REPLACE INTO icerik(slug,veri,eklendi) VALUES(?,?,?)",
                        (slug, json.dumps(veri, ensure_ascii=False),
                         datetime.now().isoformat(timespec="seconds")))
            con.commit()
        else:
            veri = {"ozet": b.get("ozet", ""), "paragraflar": []}
        if veri.get("ozet") and len(veri["ozet"]) > len(b.get("ozet") or ""):
            b["ozet"] = veri["ozet"]
        b["paragraflar"] = veri.get("paragraflar") or []
    return paket
