"""Haber gorseli secimi.

Sirayla: elle eslesme (gorseller/eslesme.json) -> haberin kendi fotografi
(kaynak yayindan) -> basliktaki kisi/kurumun Vikipedi fotografi -> kendi konu
kapagimiz (gorseller/<konu>.svg).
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
VARLIK = Path("gorseller/varliklar.json")
KOK = Path("gorseller")

AD_DURAK = {
    "bakan", "bakanı", "bakanlığı", "cumhurbaşkanı", "cumhurbaşkanlığı",
    "başbakan", "başbakanı", "başkan", "başkanı", "başkanlığı", "vali",
    "valisi", "valiliği", "sözcü", "sözcüsü", "müdür", "müdürü", "genel",
    "belediye", "belediyesi", "meclis", "meclisi", "hükümet", "hükümeti",
    "ordu", "polis", "emniyet", "mahkeme", "savcılık", "savcısı",
    "üniversite", "üniversitesi", "şirket", "şirketi", "banka", "bankası",
    "yeni", "son", "büyük", "ilk", "bu", "o", "ve", "ile", "için", "ama",
    "türkiye", "almanya", "hollanda", "avrupa", "abd", "dünya", "bölge",
    "kent", "şehir", "il", "ilçe", "gün", "yıl", "ay", "hafta", "saat",
    "parti", "partisi", "kurul", "kurulu", "komisyon", "komisyonu",
    "bakanlar", "milletvekili", "vekil", "lider", "lideri", "uzman",
    "profesör", "doktor", "hakim", "savcı", "sendika", "sendikası",
    "dernek", "derneği", "vakıf", "vakfı", "ajans", "ajansı", "kulüp",
    "kulübü", "takım", "takımı", "milli", "merkez", "merkezi",
    "başkent", "kuzey", "güney", "doğu", "batı", "hava", "deniz", "kar",
}

MARKA = {"apple", "tesla", "togg", "google", "microsoft", "openai", "nvidia",
         "samsung", "amazon", "netflix", "spotify", "tiktok", "youtube", "meta",
         "bmw", "mercedes", "volkswagen", "renault", "toyota", "ford", "byd",
         "chery", "nasa", "nato", "imf", "opec", "erdogan", "trump", "putin",
         "musk", "ozel", "kilicdaroglu", "messi", "ronaldo", "chatgpt"}

AD_DURAK_S = set()  # _sade sonrasi doldurulur

GORSEL_KOTU_AD = ("flag_of", "_flag", "map_of", "locator", "_map",
                  "coat_of_arms", "logo", "seal", "wappen", "escudo",
                  "blason", "icon", "diagram", "chart")


def _sade(metin):
    metin = unicodedata.normalize("NFKD", (metin or "").lower())
    metin = metin.replace("ı", "i").replace("İ", "i")
    return "".join(k for k in metin if not unicodedata.combining(k))


AD_DURAK_S.update(_sade(x) for x in AD_DURAK)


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


def _adaylar(baslik, metin=""):
    """Basliktaki ozel ad adaylari: once cok kelimeli adlar."""
    parcalar = re.findall(r"\S+", baslik or "")
    tam = " " + _sade(metin or baslik or "") + " "
    uzun, kisa = [], []
    i = 0
    while i < len(parcalar):
        temiz = parcalar[i].strip("\u201c\u201d\"\'\u2018\u2019()[].,;:!?|\u2014-")
        taban = re.split(r"[\'\u2019]", temiz)[0]
        if not taban or not taban[0].isupper():
            i += 1
            continue
        if _sade(taban) in AD_DURAK_S or len(taban) < 3:
            i += 1
            continue
        grup = [taban]
        j = i + 1
        while j < len(parcalar) and len(grup) < 3:
            if parcalar[j][:1] in "\u201c\"\'\u2018(":
                break
            temiz2 = parcalar[j].strip("\u201c\u201d\"\'\u2018\u2019()[].,;:!?|\u2014-")
            taban2 = re.split(r"[\'\u2019]", temiz2)[0]
            if not taban2 or not taban2[0].isupper():
                break
            if _sade(taban2) in AD_DURAK_S:
                break
            grup.append(taban2)
            j += 1
        if len(grup) > 1:
            uzun.append(" ".join(grup))
            kisa.extend(grup)
        elif _sade(grup[0]) in MARKA or "'" in temiz or "\u2019" in temiz \
                or tam.count(" " + _sade(grup[0]) + " ") >= 2:
            kisa.append(grup[0])
        i = j
    return uzun + kisa


def _onbellek():
    try:
        return json.loads(VARLIK.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _onbellek_yaz(veri):
    try:
        VARLIK.parent.mkdir(parents=True, exist_ok=True)
        VARLIK.write_text(json.dumps(veri, ensure_ascii=False, indent=0),
                          encoding="utf-8")
    except OSError:
        pass


def _vikipedi(ad):
    """Vikipedi sayfa gorseli; yoksa None. Sonuc onbellege yazilir."""
    import urllib.parse
    import urllib.request
    onbellek = _onbellek()
    if ad in onbellek:
        return onbellek[ad]
    url = None
    for dil in ("tr", "en"):
        try:
            sorgu = urllib.parse.urlencode({
                "action": "query", "titles": ad, "prop": "pageimages",
                "piprop": "thumbnail", "pithumbsize": 1280,
                "format": "json", "redirects": 1})
            istek = urllib.request.Request(
                f"https://{dil}.wikipedia.org/w/api.php?{sorgu}",
                headers={"User-Agent": "PapixNews/1.0 (papixnews@gmail.com)"})
            with urllib.request.urlopen(istek, timeout=8) as cevap:
                sayfalar = json.loads(cevap.read().decode("utf-8"))["query"]["pages"]
            for veri in sayfalar.values():
                kaynak = (veri.get("thumbnail") or {}).get("source")
                if not kaynak:
                    continue
                if _sade(ad).split()[0] not in _sade(veri.get("title") or ""):
                    continue
                if any(k in _sade(kaynak) for k in GORSEL_KOTU_AD):
                    continue
                url = kaynak.split("?")[0]
                break
        except Exception:
            pass
        if url:
            break
    onbellek[ad] = url
    _onbellek_yaz(onbellek)
    return url


def varlik_gorsel(paket):
    """Basliktaki kisi/kurum icin gercek fotograf."""
    metin = " ".join([paket.get("baslik") or "", paket.get("ozet") or ""])
    adaylar = _adaylar(paket.get("baslik") or "", metin)
    adaylar += [a for a in _adaylar(paket.get("ozet") or "", metin) if a not in adaylar]
    for ad in adaylar[:6]:
        url = _vikipedi(ad)
        if url:
            return url, ad
    return None


def sec(paket):
    """(url, tip) dondurur. tip: elle / varlik / haber / konu."""
    elle = _elle(paket)
    if elle:
        return elle, "elle"
    kural = _sade(str(_eslesme().get("_kural") or "kaynak"))
    url = paket.get("gorsel") or ""
    if kural != "konu" and _kaynak_uygun(url):
        return url, "haber"
    varlik = varlik_gorsel(paket)
    if varlik:
        return varlik[0], "varlik"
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
