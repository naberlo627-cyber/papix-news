#!/usr/bin/env python3
"""Papix News — sifir maliyetli toplama hatti.

RSS kaynaklarini okur, son 48 saatin yapay zeka haberlerini secer,
tekrarlari ayiklar ve Telegram'a hazir bulten taslagi uretir.

Kullanim: python3 topla.py [--ulke tr] [--limit 5] [--hours 48]
Cikti   : out/bulten-YYYY-MM-DD.txt
"""
import argparse
import html
import json
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

UA = "Mozilla/5.0 (compatible; PapixNews/1.0)"
ANAHTARLAR = [
    "yapay zeka", "yapay zekâ", "yz", "ai ", " ai", "openai", "chatgpt", "gemini",
    "claude", "llm", "dil modeli", "makine öğrenmesi", "machine learning", "nvidia",
    "robot", "otomasyon", "algoritma", "model",
]


def temizle(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = html.unescape(s)
    return re.sub(r"\s+", " ", s).strip()


def tarih(metin):
    if not metin:
        return None
    metin = metin.strip()
    try:
        return parsedate_to_datetime(metin)
    except Exception:
        pass
    try:
        return datetime.fromisoformat(metin.replace("Z", "+00:00"))
    except Exception:
        return None


def indir(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read()


def oku(kaynak, xml_bytes):
    # bozuk karakterleri temizle (bazi RSS'ler kontrol karakteri iceriyor)
    metin = xml_bytes.decode("utf-8", "replace")
    metin = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", metin)
    # kacislanmamis & karakterlerini duzelt
    metin = re.sub(r"&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)", "&amp;", metin)
    kok = ET.fromstring(metin)
    kayitlar = []
    for el in kok.iter():
        et = el.tag.split("}")[-1]
        if et not in ("item", "entry"):
            continue
        alan = {c.tag.split("}")[-1]: (c.text or "") for c in el}
        for c in el:
            if c.tag.split("}")[-1] == "link":
                alan["link"] = c.get("href") or (c.text or "")
        baslik = temizle(alan.get("title", ""))
        ozet = temizle(alan.get("description") or alan.get("summary") or alan.get("content") or "")
        link = (alan.get("link") or "").strip()
        t = tarih(alan.get("pubDate") or alan.get("published") or alan.get("updated"))
        if baslik and link:
            kayitlar.append({
                "baslik": baslik, "ozet": ozet, "link": link,
                "tarih": t, "kaynak": kaynak,
            })
    return kayitlar


ENGEL = ["silah", "tüfek", "füze", "bomba", "savaş", "ölüm", "cinayet", "intihar", "kaza"]


def ilgili(h):
    metin = (h["baslik"] + " " + h["ozet"]).lower()
    if any(k in metin for k in ENGEL):
        return False
    return any(k in metin for k in ANAHTARLAR)


def benzer(a, b):
    def kelime(s):
        return set(re.findall(r"\w+", s.lower()))
    x, y = kelime(a), kelime(b)
    return len(x & y) / max(1, len(x | y)) > 0.5


def kacis(s):
    return html.escape(s or "", quote=False)


def kok_alan(host):
    p = (host or "").lower().split(".")
    if len(p) >= 3 and p[-2] in ("com", "co", "org", "net", "gov", "edu") and len(p[-1]) == 2:
        return ".".join(p[-3:])
    return ".".join(p[-2:])


def link_gecerli(link, izinli):
    try:
        u = urllib.parse.urlparse(link)
    except ValueError:
        return False
    if u.scheme not in ("http", "https") or not u.hostname:
        return False
    h = u.hostname.lower()
    return any(h == d or h.endswith("." + d) for d in izinli)


def kisalt(metin, sinir=240):
    metin = metin.strip()
    if not metin:
        return ""
    cumleler = re.split(r"(?<=[.!?])\s+", metin)
    out = ""
    for c in cumleler:
        if len(out) + len(c) > sinir and out:
            break
        out += (" " if out else "") + c
    govde = out or metin
    if len(govde) > sinir:
        govde = govde[:sinir].rsplit(" ", 1)[0] + "…"
    return govde


def bulten(kayitlar, ulke, tarih_str):
    satirlar = [f"<b>Günaydın. {tarih_str} — {len(kayitlar)} gelişme</b>", ""]
    for i, h in enumerate(kayitlar, 1):
        satirlar.append(f"<b>{i}. {kacis(h['baslik'])}</b>")
        if h["ozet"]:
            satirlar.append(kacis(kisalt(h["ozet"])))
        satirlar.append(f'<a href="{html.escape(h["link"], quote=True)}">Kaynak: {kacis(h["kaynak"])}</a>')
        satirlar.append("")
    satirlar.append("<i>Papix News · her sabah 08:00</i>")
    return "\n".join(satirlar)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ulke", default="tr")
    ap.add_argument("--limit", type=int, default=5)
    ap.add_argument("--hours", type=int, default=48)
    a = ap.parse_args()

    ulkeler = json.loads(Path("ulkeler.json").read_text(encoding="utf-8"))
    ulke = next(c for c in ulkeler if c["kod"] == a.ulke)

    izinli = {kok_alan(urllib.parse.urlparse(k["url"]).hostname) for k in ulke["kaynaklar"]}
    esik = datetime.now(timezone.utc) - timedelta(hours=a.hours)
    hepsi, hatalar = [], []
    for k in ulke["kaynaklar"]:
        try:
            kayitlar = oku(k["ad"], indir(k["url"]))
            hepsi.extend(kayitlar)
            print(f"{k['ad']:<18} {len(kayitlar):>3} kayıt", file=sys.stderr)
        except Exception as e:
            hatalar.append(k["ad"])
            print(f"{k['ad']:<18} HATA: {e}", file=sys.stderr)

    # son 48 saat + konu filtresi
    secili = []
    for h in hepsi:
        if h["tarih"]:
            t = h["tarih"] if h["tarih"].tzinfo else h["tarih"].replace(tzinfo=timezone.utc)
            if t < esik:
                continue
        if ilgili(h) and link_gecerli(h["link"], izinli):
            secili.append(h)

    # tekrar ayiklama (baslik benzerligi)
    tekil = []
    for h in sorted(secili, key=lambda x: x["tarih"] or datetime.min.replace(tzinfo=timezone.utc), reverse=True):
        if not any(benzer(h["baslik"], t["baslik"]) for t in tekil):
            tekil.append(h)

    # kaynak cesitliligi: ayni kaynaktan en fazla 2 haber
    secilen, sayac = [], {}
    for h in tekil:
        if sayac.get(h["kaynak"], 0) >= 2:
            continue
        secilen.append(h)
        sayac[h["kaynak"]] = sayac.get(h["kaynak"], 0) + 1
        if len(secilen) >= a.limit:
            break
    if not secilen:
        sys.exit("Uygun haber bulunamadi.")

    aylar = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
             "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
    n = datetime.now()
    bugun = f"{n.day} {aylar[n.month-1]}"
    metin = bulten(secilen, ulke["ulke"], bugun)

    out = Path("out")
    out.mkdir(exist_ok=True)
    dosya = out / f"bulten-{datetime.now():%Y-%m-%d}-{a.ulke}.txt"
    dosya.write_text(metin, encoding="utf-8")

    print(f"\n{len(hepsi)} kayıt → {len(secili)} ilgili → {len(tekil)} tekil → {len(secilen)} seçildi", file=sys.stderr)
    if hatalar:
        print(f"ulaşılamayan kaynak: {', '.join(hatalar)}", file=sys.stderr)
    print(f"yazıldı: {dosya}")
    print("-" * 60)
    print(metin)


if __name__ == "__main__":
    main()
