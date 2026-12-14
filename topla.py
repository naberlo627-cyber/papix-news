#!/usr/bin/env python3
"""Papix News — haber toplama ve bulten uretimi.

Kaynaklar ulke dosyasinda kategori kategori tanimli. Her kategoriden en iyi
haber secilir, en yuksek puanli haber manset olur. Toplam 10 haber.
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
from zoneinfo import ZoneInfo

UA = "Mozilla/5.0 (compatible; PapixNews/1.0)"
ENGEL = ["silah", "tüfek", "füze", "bomba", "savaş", "ölüm", "cinayet", "intihar", "kaza"]
YZ = ["yapay zeka", "yapay zekâ", "openai", "chatgpt", "gemini", "claude", "llm",
      "dil modeli", "makine öğrenmesi", "model", "ai "]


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
    metin = xml_bytes.decode("utf-8", "replace")
    metin = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", metin)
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
            kayitlar.append({"baslik": baslik, "ozet": ozet, "link": link,
                             "tarih": t, "kaynak": kaynak})
    return kayitlar


TR_HARF = set("ığşçöüİĞŞÇÖÜ")


def buyuk(s, dil="tr"):
    s = s or ""
    return s.replace("i", "İ").upper() if dil == "tr" else s.upper()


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


def kisalt(metin, sinir=210):
    metin = (metin or "").strip()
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


def kaynak_listesi(ulke):
    for kat in ulke["kategoriler"]:
        for k in kat["kaynaklar"]:
            yield kat["kod"], kat["ad"], k


def yz_mi(h):
    metin = (h.get("baslik", "") + " " + h.get("ozet", "")).lower()
    return any(k in metin for k in YZ)


def uygun_mu(h):
    metin = (h.get("baslik", "") + " " + h.get("ozet", "")).lower()
    return not any(k in metin for k in ENGEL)


def puan(h, bas=None, bit=None):
    s = 0.0
    t = h.get("tarih")
    if t:
        if t.tzinfo is None:
            t = t.replace(tzinfo=timezone.utc)
        yas = (datetime.now(timezone.utc) - t).total_seconds() / 3600
        s += max(0.0, 30 - yas)
        if bas and t >= bas and (not bit or t <= bit):
            s += 20
    b = h.get("baslik", "")
    if 35 <= len(b) <= 115:
        s += 4
    if re.search(r"\d", b):
        s += 2
    if len(h.get("ozet", "")) >= 120:
        s += 2
    s += h.get("agirlik", 0)
    return s


def benzer(a, b):
    def kelime(s):
        return set(re.findall(r"\w+", s.lower()))
    x, y = kelime(a), kelime(b)
    return len(x & y) / max(1, len(x | y)) > 0.5


def sec(kayitlar, ulke, limit=10, bas=None, bit=None):
    izinli = set()
    for _, _, k in kaynak_listesi(ulke):
        h = urllib.parse.urlparse(k["url"]).hostname or ""
        for v in {h, h[6:] if h.startswith("feeds.") else h, h.replace("bbci.", "bbc.")}:
            izinli.add(kok_alan(v))
    aday = []
    for h in kayitlar:
        if not link_gecerli(h["link"], izinli) or not uygun_mu(h):
            continue
        aday.append(h)

    anahtar = lambda h: puan(h, bas, bit)
    tekil = []
    for h in sorted(aday, key=anahtar, reverse=True):
        if not any(benzer(h["baslik"], x["baslik"]) for x in tekil):
            tekil.append(h)

    gruplar = {}
    for h in tekil:
        gruplar.setdefault(h.get("kategori", ""), []).append(h)

    secilen = []
    sayac = {}
    for kat in ulke["kategoriler"]:
        g = gruplar.get(kat["kod"], [])
        if kat.get("filtre") == "yz":
            g = [h for h in g if yz_mi(h)] or g
        if kat.get("dil") == "tr":
            g = [h for h in g if any(c in TR_HARF for c in h["baslik"])] or g
        if g:
            secilen.append(g[0])
            sayac[kat["kod"]] = 1

    kalan = [h for g in gruplar.values() for h in g if h not in secilen]
    kalan.sort(key=anahtar, reverse=True)
    for h in kalan:
        if len(secilen) >= limit:
            break
        if sayac.get(h.get("kategori", ""), 0) >= 2:
            continue
        secilen.append(h)
        sayac[h.get("kategori", "")] = sayac.get(h.get("kategori", ""), 0) + 1

    secilen.sort(key=anahtar, reverse=True)
    if not secilen:
        return []
    manset, geri = secilen[0], secilen[1:]
    sira = {kat["kod"]: i for i, kat in enumerate(ulke["kategoriler"])}
    geri.sort(key=lambda h: (sira.get(h.get("kategori", ""), 99), -anahtar(h)))
    return ([manset] + geri)[:limit]


def pencere(ulke, mod):
    tz = ZoneInfo(ulke.get("saat_dilimi", "Europe/Istanbul"))
    n = datetime.now(tz)
    if mod != "gece":
        return datetime.now(timezone.utc) - timedelta(hours=24), None
    bas = n.replace(hour=0, minute=0, second=0, microsecond=0)
    bit = n.replace(hour=7, minute=0, second=0, microsecond=0)
    if n < bit:
        bas -= timedelta(days=1)
        bit -= timedelta(days=1)
    return bas.astimezone(timezone.utc), bit.astimezone(timezone.utc)


def bulten_metni(secilen, ulke):
    tz = ZoneInfo(ulke.get("saat_dilimi", "Europe/Istanbul"))
    n = datetime.now(tz)
    aylar = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
             "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
    satirlar = [f"<b>Günaydın. {n.day} {aylar[n.month - 1]} — {len(secilen)} haber</b>", ""]
    onceki = None
    for i, h in enumerate(secilen, 1):
        ad = buyuk(h.get("kategori_ad"), ulke.get("dil", "tr"))
        if i == 1:
            satirlar.append(f"<b>MANŞET · {ad}</b>")
        elif ad != onceki:
            satirlar.append(f"<b>{ad}</b>")
        onceki = ad
        satirlar.append(f"<b>{i}. {kacis(h['baslik'])}</b>")
        if h.get("ozet"):
            satirlar.append(kacis(kisalt(h["ozet"])))
        satirlar.append(f'<a href="{html.escape(h["link"], quote=True)}">Kaynak: {kacis(h["kaynak"])}</a>')
        satirlar.append("")
    satirlar.append("<i>Papix News · her sabah 08:00</i>")
    return "\n".join(satirlar)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ulke", default="tr")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--pencere", choices=["24s", "gece"], default="24s")
    a = ap.parse_args()

    ulkeler = json.loads(Path("ulkeler.json").read_text(encoding="utf-8"))
    ulke = next(c for c in ulkeler if c["kod"] == a.ulke)

    kat_agirlik = {k["kod"]: k.get("agirlik", 0) for k in ulke["kategoriler"]}
    kayitlar = []
    for kod, ad, k in kaynak_listesi(ulke):
        try:
            rs = oku(k["ad"], indir(k["url"]))
        except Exception as e:
            print(f"{k['ad']:<18} HATA: {e}", file=sys.stderr)
            continue
        for h in rs:
            h["kategori"] = kod
            h["kategori_ad"] = ad
            h["agirlik"] = kat_agirlik.get(kod, 0)
        kayitlar += rs
        print(f"{ad:<14} {k['ad']:<18} {len(rs):>3} kayıt", file=sys.stderr)

    bas, bit = pencere(ulke, a.pencere)
    secilen = sec(kayitlar, ulke, a.limit, bas, bit)
    if len(secilen) < a.limit and a.pencere == "gece":
        secilen = sec(kayitlar, ulke, a.limit)

    if not secilen:
        sys.exit("Uygun haber bulunamadi.")

    metin = bulten_metni(secilen, ulke)
    out = Path("out")
    out.mkdir(exist_ok=True)
    dosya = out / f"bulten-{datetime.now():%Y-%m-%d}-{a.ulke}.txt"
    dosya.write_text(metin, encoding="utf-8")
    print(f"\n{len(kayitlar)} kayıt → {len(secilen)} haber → {dosya}", file=sys.stderr)
    print("-" * 60)
    print(metin)


if __name__ == "__main__":
    main()
