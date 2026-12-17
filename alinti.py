"""Haberin icindeki one cikan sozu ve sozu soyleyen kisiyi bulur.

Iki yol var: kural (hizli, anahtar gerekmez) ve model (anahtar varsa).
Modelin dondurdugu soz metinde birebir gecmiyorsa atilir; uydurma soz girmez.
"""
import json
import re
import unicodedata
from pathlib import Path

ONBELLEK = Path("out/alintilar.json")
PORTRE = Path("out/portreler.json")

TIRNAK = (
    re.compile(r"“([^“”]{40,400})”"),
    re.compile(r"„([^„“]{40,400})“"),
    re.compile(r"«([^«»]{40,400})»"),
)

FIIL = ("dedi", "söyledi", "belirtti", "kaydetti", "ifade etti", "ifadelerini",
        "vurguladı", "açıkladı", "konuştu", "ekledi", "değerlendirdi", "savundu",
        "kullandı", "işaret etti", "dile getirdi", "yanıtladı", "sagte",
        "erklärte", "betonte", "forderte", "zei", "verklaarde", "benadrukte")

UNVAN = {"başkanı", "başkan", "bakanı", "bakan", "sözcüsü", "sözcü", "profesör",
         "prof", "dr", "ceo", "müdürü", "müdür", "lideri", "lider", "başsavcı",
         "vali", "valisi", "rektör", "rektörü", "şefi", "direktörü", "vekili",
         "temsilcisi", "kurucusu", "avukatı", "sekreteri", "danışmanı",
         "editörü", "yazarı", "ekonomisti", "analisti", "uzmanı",
         "araştırmacısı", "minister", "sprecher", "chef", "voorzitter",
         "woordvoerder"}

KURUM = ("bakanlığı", "belediyesi", "üniversitesi", "şirketi", "kulübü",
         "partisi", "bankası", "merkezi", "ajansı", "kurumu", "vakfı",
         "derneği", "komisyonu", "meclisi", "bakanlık")

BAGLAC = {"ve", "ile", "için"}

SISTEM = """Haber metninden, konusunda yetkin bir kisinin dogrudan sozunu cikar.

Kurallar:
- Soz metinde tirnak icinde gecmeli; kelimesi kelimesine aynen kopyala.
- Kisi gercek bir insan olmali (kurum, sirket, ulke degil).
- Konusunda yetkili biri olmali: bakan, baskan, yonetici, uzman, profesor,
  sozc u, oyuncu, teknik direktor gibi.
- Uygun soz yoksa sadece YOK yaz.

Sadece su JSON'u dondur:
{"ad": "Ad Soyad", "rol": "Gorevi", "alinti": "sozun tamami"}
"""


def _sade(metin):
    return "".join(c for c in unicodedata.normalize("NFKD", metin.lower())
                   if not unicodedata.combining(c))


UNVAN_S = {_sade(x) for x in UNVAN}
KURUM_S = tuple(_sade(x) for x in KURUM)
BAG_S = {_sade(x) for x in BAGLAC}


def _kisi(once):
    kelimeler = once.split()
    i = len(kelimeler)
    ad = []
    while i > 0 and len(ad) < 3:
        t = kelimeler[i - 1].strip(".,;:()\"'’")
        if not t:
            i -= 1
            continue
        if t[:1].isupper() and _sade(t) not in UNVAN_S and not _sade(t).endswith(KURUM_S):
            ad.insert(0, t)
            i -= 1
        else:
            break
    if not ad:
        return None
    rol = []
    j = i
    while j > 0 and len(rol) < 4:
        t = kelimeler[j - 1].strip(".,;:()\"'’")
        if t[:1].isupper() or _sade(t) in BAG_S:
            rol.insert(0, t)
            j -= 1
        else:
            break
    if rol and _sade(rol[-1]) not in UNVAN_S:
        rol = []
    return " ".join(ad), " ".join(rol)


def _cumle(metin, bas, son):
    b = max(metin.rfind(".", 0, bas), metin.rfind("!", 0, bas),
            metin.rfind("?", 0, bas)) + 1
    s = [x for x in (metin.find(".", son), metin.find("!", son),
                     metin.find("?", son)) if x > 0]
    return metin[b:min(s) if s else len(metin)], b


def kural_ile(metin, giris=""):
    adaylar = []
    for kalip in TIRNAK:
        for m in kalip.finditer(metin):
            alinti = " ".join(m.group(1).split())
            if not 60 <= len(alinti) <= 360:
                continue
            cumle, bas = _cumle(metin, m.start(), m.end())
            if not any(f in _sade(cumle) for f in FIIL):
                continue
            kisi = _kisi(metin[bas:m.start()])
            if not kisi:
                continue
            ad, rol = kisi
            if not rol:
                continue
            if giris and alinti[:40] in giris:
                continue
            adaylar.append((len(alinti), ad, rol, alinti))
    if not adaylar:
        return None
    adaylar.sort(key=lambda x: -x[0])
    _, ad, rol, alinti = adaylar[0]
    return {"ad": ad, "rol": rol, "alinti": alinti}


def _temiz_soz(soz):
    return " ".join(soz.replace("“", "").replace("”", "").replace("„", "")
                    .replace("“", "").replace('"', "").split())


def model_ile(metin, kaynak=""):
    tum = metin + " " + kaynak
    if not any(k in tum for k in ("“", "„", "«")):
        return None
    try:
        import ai
        cevap = ai._openai_uyumlu(SISTEM + "\n\nMETIN:\n" + tum[:3500])
    except Exception:
        return None
    if not cevap or "YOK" == cevap.strip().upper():
        return None
    try:
        veri = json.loads(re.search(r"\{.*\}", cevap, re.S).group(0))
    except Exception:
        return None
    ad = " ".join(str(veri.get("ad") or "").split())
    rol = " ".join(str(veri.get("rol") or "").split())
    soz = _temiz_soz(str(veri.get("alinti") or ""))
    if not ad or not soz or len(soz) < 50 or len(soz) > 360:
        return None
    if soz not in _temiz_soz(tum):
        return None
    if len(ad.split()) > 4 or any(c.isdigit() for c in ad):
        return None
    if len(rol.split()) > 6:
        rol = ""
    return {"ad": ad, "rol": rol, "alinti": soz}


def _oku(yol):
    if yol.exists():
        try:
            return json.loads(yol.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def _yaz(yol, veri):
    yol.parent.mkdir(exist_ok=True)
    yol.write_text(json.dumps(veri, ensure_ascii=False, indent=0), encoding="utf-8")


def portre(ad, onbellek=None):
    """Vikipedi vesikaligi; yoksa None."""
    import urllib.parse
    import urllib.request
    onbellek = _oku(PORTRE) if onbellek is None else onbellek
    if ad in onbellek:
        return onbellek[ad]
    url = None
    for dil in ("tr", "en"):
        try:
            sorgu = urllib.parse.urlencode({
                "action": "query", "titles": ad, "prop": "pageimages",
                "piprop": "thumbnail", "pithumbsize": 200,
                "format": "json", "redirects": 1})
            req = urllib.request.Request(
                f"https://{dil}.wikipedia.org/w/api.php?{sorgu}",
                headers={"User-Agent": "PapixNews/1.0 (papixnews@gmail.com)"})
            with urllib.request.urlopen(req, timeout=6) as r:
                sayfalar = json.loads(r.read().decode("utf-8"))["query"]["pages"]
            for veri in sayfalar.values():
                kaynak = (veri.get("thumbnail") or {}).get("source")
                if kaynak:
                    url = kaynak
                    break
        except Exception:
            pass
        if url:
            break
    onbellek[ad] = url
    return url


def bul(paket):
    """Bulten maddesi icin alinti verisi."""
    slug = paket.get("slug") or ""
    onbellek = _oku(ONBELLEK)
    if slug and slug in onbellek:
        return onbellek[slug] or None
    metin = " ".join([paket.get("ozet") or ""]
                     + [p for p in (paket.get("paragraflar") or []) if p])
    metin = " ".join(metin.split())
    kaynak = " ".join(x.get("ozet") or "" for x in (paket.get("kaynak_ozetleri") or []))
    kaynak = " ".join(kaynak.split())
    sonuc = None
    if metin:
        giris = metin[:320]
        sonuc = (kural_ile(metin, giris) or kural_ile(kaynak, giris)
                 or model_ile(metin, kaynak))
    if sonuc:
        sonuc["foto"] = portre(sonuc["ad"])
    if slug:
        onbellek[slug] = sonuc
        _yaz(ONBELLEK, onbellek)
    return sonuc
