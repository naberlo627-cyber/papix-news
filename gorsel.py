"""Haber gorseli secimi.

Sirayla: elle eslesme (gorseller/eslesme.json) -> kaynak fotografi (yeterince
buyuk ve yer tutucu degilse) -> kendi konu kapagimiz (gorseller/<konu>.svg).
"""

import json
import re
import shutil
import unicodedata
from pathlib import Path

KONULAR = [
    ("spor", ("futbol", "mac ", "gol ", "lig", "takim", "teknik direktor",
              "transfer", "basketbol", "tenis", "olimpiyat", "sampiyon",
              "fussball", "voetbal", "handball", "formel 1", "fenerbahce",
              "galatasaray", "besiktas", "trabzonspor", "maci ", "maclar",
              "golcu", "penalti", "derbi")),
    ("savunma", ("siper", "fuze", "iha", "drone", "savunma", "asker", "nato ",
                 "ordu", "savas ucur", "verteidigung", "defensie", "military")),
    ("yapay_zeka", ("yapay zeka", "yapay zekâ", "chatgpt", "openai", "gemini",
                    "algoritma", "robot", "ki-modell", "künstliche intelligenz",
                    "kunstmatige intelligentie", "makine ogren", "llm")),
    ("teknoloji", ("apple", "iphone", "ipad", "macbook", "google", "microsoft",
                   "samsung", "android", "yazilim", "cip", "yonga", "teknoloji",
                   "internet", "sosyal medya", "uygulama", "veri merkezi",
                   "youtube", "meta ", "tiktok", "software")),
    ("ekonomi", ("borsa", "enflasyon", "faiz", "dolar", "euro", "gram altin", "butce",
                 "ihracat", "ithalat", "ekonomi", "piyasa", "hisse", "banka",
                 "kripto", "bitcoin", "zinsen", "inflatie", "beurs", "markt")),
    ("otomotiv", ("otomobil", "arac", "tesla", "togg", "chery", "bmw", "mercedes",
                  "volkswagen", "renault", "elektrikli arac", "auto", "wagen",
                  "otogaz", "lastik")),
    ("enerji", ("enerji", "petrol", "dogal gaz", "elektrik kesint", "nukleer",
                "gunes enerjisi", "ruzgar enerjisi", "ruzgar turbini", "opec",
                "energie", "stroom", "aardgas")),
    ("egitim", ("egitim", "okul", "universite", "ogrenci", "sinav", "yks",
                "ogretmen", "burs", "schule", "onderwijs")),
    ("saglik", ("saglik", "hastane", "asi", "virus", "grip", "doktor", "hastalik",
                "kanser", "ilac", "salgin", "gesundheit", "gezondheid", "obez")),
    ("siyaset", ("secim", "meclis", "bakan", "cumhurbaskani", "parti",
                 "milletvekili", "hukumet", "parlamento", "kanun", "yasa",
                 "wahl", "regering", "verkiezing", "kabinesi")),
    ("dunya", ("savas", "baris", "zirve", "g20", "nato", "gocmen", "siginma",
               "ukrayna", "rusya", "abd ", "cin ", "krieg", "oorlog", "vrede")),
    ("kultur", ("film", "dizi", "muzik", "sergi", "kitap", "sanat", "festival",
                "tiyatro", "konser", "roman", "muzikal")),
    ("bilim", ("uzay", "nasa", "uydu", "astronom", "iklim", "deprem", "bilim",
               "arastirma", "kesif", "raumfahrt", "klimaat", "onderzoek")),
]

KATEGORI = {
    "yapay zeka": "yapay_zeka", "yapay zekâ": "yapay_zeka",
    "ai & tech": "teknoloji", "ki & technik": "teknoloji",
    "ekonomi": "ekonomi", "wirtschaft": "ekonomi", "economie": "ekonomi",
    "spor": "spor", "sport": "spor", "dunya sporu": "spor",
    "siyaset": "siyaset", "dunya": "dunya",
    "egitim & saglik": "egitim",
    "magazin": "kultur",
}

KOTU = ("logo", "icon", "sprite", "avatar", "favicon", "placeholder", "dummy",
        "default", "no-image", "noimage", "pixel.gif", "1x1", "paylas-default",
        "brand-default", "blank")

ESLESME = Path("gorseller/eslesme.json")
KOK = Path("gorseller")


def _sade(metin):
    metin = unicodedata.normalize("NFKD", (metin or "").lower())
    metin = metin.replace("ı", "i").replace("İ", "i")
    return "".join(k for k in metin if not unicodedata.combining(k))


def _eslesme():
    try:
        return json.loads(ESLESME.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def konu(paket):
    kategori = _sade(paket.get("kategori_ad") or "").strip()
    if kategori in KATEGORI:
        return KATEGORI[kategori]
    metin = " " + _sade(paket.get("baslik") or "") + " "
    for ad, kelimeler in KONULAR:
        for k in kelimeler:
            k = _sade(k).strip()
            son = r"\b" if len(k) <= 4 else ""
            if re.search(r"\b" + re.escape(k) + son, metin):
                return ad
    return "genel"


def _elle(paket):
    veri = _eslesme()
    slug = paket.get("slug") or ""
    if slug and slug in veri:
        return veri[slug]
    metin = _sade(" ".join([paket.get("baslik") or "", paket.get("ozet") or ""]))
    for anahtar, dosya in veri.items():
        if anahtar.startswith("_") or not isinstance(dosya, str):
            continue
        if _sade(anahtar) and _sade(anahtar) in metin:
            return dosya
    return None


def _kaynak_uygun(url):
    a = (url or "").lower()
    if not a.startswith("http") or any(k in a for k in KOTU):
        return False
    for olcu in re.findall(r"[?&](?:w|width)=(\d+)", a):
        if int(olcu) < 500:
            return False
    return True


def sec(paket):
    """(url, tip) dondurur. tip: elle / haber / konu."""
    elle = _elle(paket)
    if elle:
        return elle, "elle"
    kural = _sade(str(_eslesme().get("_kural") or "kaynak"))
    url = paket.get("gorsel") or ""
    if kural != "konu" and _kaynak_uygun(url):
        return url, "haber"
    return f"gorseller/{konu(paket)}.svg", "konu"


def yaz():
    """Kendi gorsellerimizi site agacina kopyala."""
    hedef = Path("site/gorseller")
    hedef.mkdir(parents=True, exist_ok=True)
    for dosya in list(KOK.glob("*.svg")) + list(KOK.glob("*.jpg")) + \
            list(KOK.glob("*.jpeg")) + list(KOK.glob("*.png")) + \
            list(KOK.glob("*.webp")):
        kopya = hedef / dosya.name
        if not kopya.exists() or kopya.read_bytes() != dosya.read_bytes():
            shutil.copy2(dosya, kopya)
    return hedef
