#!/usr/bin/env python3
"""Papix News — haber toplama ve bulten uretimi.

Kaynaklar ulke dosyasinda kategori kategori tanimli. Her kategoriden en iyi
haber secilir, en yuksek puanli haber manset olur. Toplam 10 haber.
"""
import argparse
import hashlib
import html
import json
import io
import sqlite3
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, time, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

UA = "Mozilla/5.0 (compatible; PapixNews/1.0)"
ENGEL = ["silah", "tüfek", "füze", "bomba", "savaş", "ölüm", "cinayet", "intihar", "kaza"]
TIK = ("şok", "inanılmaz", "bomba gibi", "olay yaratan", "izle", "galeri", "foto galeri",
       "video", "canlı yayın", "son dakika", "flaş", "iddia", "bakın", "işte", "yılın")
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
    t = None
    try:
        t = parsedate_to_datetime(metin)
    except Exception:
        try:
            t = datetime.fromisoformat(metin.replace("Z", "+00:00"))
        except Exception:
            return None
    if t is not None and t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    return t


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
        ham = ET.tostring(el, encoding="unicode")
        gorsel = ""
        for pat in (r'<media:thumbnail[^>]+url="([^"]+)"',
                    r'<media:content[^>]+url="([^"]+)"',
                    r'<enclosure[^>]+type="image[^"]*"[^>]+url="([^"]+)"',
                    r'<enclosure[^>]+url="([^"]+)"[^>]+type="image[^"]*"',
                    r'<img[^>]+src="([^"]+)"'):
            m = re.search(pat, ham)
            if m:
                gorsel = m.group(1).strip()
                break
        if gorsel.startswith("//"):
            gorsel = "https:" + gorsel
        if not gorsel.startswith("http"):
            gorsel = ""
        if baslik and link:
            kayitlar.append({"baslik": baslik, "ozet": ozet, "link": link,
                             "tarih": t, "kaynak": kaynak, "gorsel": gorsel})
    return kayitlar


TR_HARF = set("ığşçöüİĞŞÇÖÜ")


def buyuk(s, dil="tr"):
    s = s or ""
    return s.replace("i", "İ").upper() if dil == "tr" else s.upper()


SPOR_K = ["maç", "gol", "takım", "lig", "futbol", "basketbol", "transfer", "teknik direktör",
          "şampiyon", "kupa", "puan", "derbi", "sakat", "hakem", "milli takım", "uefa",
          "fifa", "form", "antrenman", "sözleşme", "golcü", "stoper", "kaleci"]
MAGAZIN_K = ["magazin", "ünlü", "oyuncu", "şarkıcı", "dizi", "film", "konser", "evlilik",
             "boşanma", "moda", "sanatçı", "celeb", "sahne", "albüm", "gala", "rol"]
EGLENCELI = ["şaka", "komik", "mizah", "eğlence", "sürpriz", "kutlama", "festival",
             "konser", "yarışma", "rekor", "gülümseten", "sevinç", "şenlik", "karnaval"]
ILGINC = ["keşif", "bilim", "araştırma", "uzay", "nasa", "fosil", "ilk kez",
          "şaşırtıcı", "gizem", "yüzyıl", "milyon yıl", "bulundu", "ortaya çıktı",
          "tuhaf", "garip"]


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
    baslik = h.get("baslik", "")
    metin = (baslik + " " + h.get("ozet", "")).lower()
    if any(k in metin for k in ENGEL):
        return False
    if any(k in baslik.lower() for k in TIK):
        return False
    if "!" in baslik or baslik.count('"') >= 2:
        return False
    return len(baslik) >= 25


ING = set("""a an the and or but of to in on at by for with from that this these those
is are was were be been has have had will would can could should not no it its he she
they them his her their who which what when where why how as if than then so up out
about over into after before more most also one two new says said""".split())


def dil_uygun(h):
    """Turkce bultende Ingilizce metin tasima."""
    metin = (h.get("baslik", "") + " " + h.get("ozet", "")).lower()
    kelimeler = re.findall(r"[a-z]+", metin)
    if len(kelimeler) < 6:
        return True
    oran = sum(1 for k in kelimeler if k in ING) / len(kelimeler)
    return oran < 0.12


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


DURAK = set("ve ile bir bu da de mi ne için gibi olan olarak çok daha en son ama "
            "yine göre kadar sonra önce tüm bütün her".split())


def benzer(a, b):
    def kelime(s):
        return {w[:5] for w in re.findall(r"\w+", s.lower())
                if len(w) > 3 and w not in DURAK}
    x, y = kelime(a), kelime(b)
    if not x or not y:
        return False
    ortak = len(x & y)
    return ortak >= 2 and ortak / max(1, len(x | y)) > 0.33


AJANS = ("aa.com.tr", "anadolu", "iha.com.tr", "dha.com.tr", "gettyimages",
         "shutterstock", "alamy", "depophotos", "imago-images", "apimages")

UA = ("Mozilla/5.0 (compatible; PapixNews/1.0; +https://papixnews.com.tr)")

_OG_KALIP = (r'property=["\']og:image:secure_url["\']\s+content=["\']([^"\']+)',
             r'property=["\']og:image["\']\s+content=["\']([^"\']+)',
             r'content=["\']([^"\']+)["\']\s+property=["\']og:image',
             r'name=["\']twitter:image["\']\s+content=["\']([^"\']+)')


GORSEL_KOTU = ("dummy", "default", "placeholder", "no-image", "noimage",
               "logo", "fallback", "brand-default", "paylas-default")


def gorsel_uygun(url):
    """Kanal logosu / yer tutucu gorselleri adresten ayiklar."""
    a = (url or "").lower()
    if not a.startswith("http"):
        return False
    return not any(k in a for k in GORSEL_KOTU)


def gorsel_icerik_iyi(url, zaman=8):
    """Duz zeminli logo/yer tutucu gorselleri icerikten ayiklar."""
    try:
        from PIL import Image
    except Exception:
        return True
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=zaman) as y:
            ham = y.read(400_000)
        im = Image.open(io.BytesIO(ham)).convert("RGB")
    except Exception:
        return True
    g, yuk = im.size
    if g < 480 or yuk < 240:
        return False
    if g / max(yuk, 1) > 2.6:
        return False
    kucuk = im.resize((64, 36))
    renkler = kucuk.getcolors(64 * 36) or []
    if renkler and max(renkler)[0] / (64 * 36) > 0.40:
        return False
    return True


def _gorsel_db(db="papix.db"):
    con = sqlite3.connect(db, timeout=30)
    con.execute("CREATE TABLE IF NOT EXISTS gorsel_v2(link TEXT PRIMARY KEY, url TEXT, eklendi TEXT)")
    con.commit()
    return con


def og_gorsel(link, zaman=6):
    """Haber sayfasindan birincil gorseli (og:image) ceker."""
    con = _gorsel_db()
    try:
        r = con.execute("SELECT url FROM gorsel_v2 WHERE link=?", (link,)).fetchone()
        if r:
            return r[0] or ""
        req = urllib.request.Request(link, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=zaman) as y:
            ham = y.read(400_000).decode("utf-8", "ignore")
        url = ""
        for kalip in _OG_KALIP:
            m = re.search(kalip, ham, re.I)
            if m:
                url = m.group(1).strip()
                break
        if url.startswith("//"):
            url = "https:" + url
        elif url.startswith("/"):
            url = urllib.parse.urljoin(link, url)
        if not url.startswith("http") or not gorsel_uygun(url) or not gorsel_icerik_iyi(url):
            url = ""
        con.execute("INSERT OR REPLACE INTO gorsel_v2(link, url, eklendi) VALUES(?,?,?)",
                    (link, url, datetime.now(timezone.utc).isoformat()))
        con.commit()
        return url
    except Exception:
        return ""
    finally:
        con.close()


DEVLET = ("trt", "anadolu", "aa.com.tr", "iha.com.tr", "dw", "deutsche welle",
          "tagesschau", "ard", "zdf", "nos.nl", "npb", "bbc.co.uk", "bbc.com")

KOKLU = ("hürriyet", "hurriyet", "milliyet", "cumhuriyet", "sabah", "sözcü", "sozcu",
         "habertürk", "haberturk", "ntv", "cnn türk", "cnnturk", "akşam", "aksam",
         "star", "yeni şafak", "takvim", "birgün", "birgun", "bild", "spiegel",
         "faz", "süddeutsche", "sueddeutsche", "zeit", "welt", "nrc", "volkskrant",
         "telegraaf", "ad.nl", "dunya", "dünya")


def kaynak_sira(ad):
    """0 birincil, 1 devlet, 2 koklu, 3 diger."""
    a = (ad or "").lower()
    if any(x in a for x in DEVLET):
        return 1
    if any(x in a for x in KOKLU):
        return 2
    return 3


def _aday_linkler(h):
    adlar = h.get("kaynaklar") or []
    aday = [(0, h["link"])]
    for i, link in enumerate(h.get("linkler") or []):
        ad = adlar[i] if i < len(adlar) else ""
        if link and link != h["link"]:
            aday.append((kaynak_sira(ad), link))
    return [link for _, link in aday[:1] + sorted(aday[1:], key=lambda x: x[0])]


def gorsel_tamamla(haberler, sinir=25):
    """Gorseli olmayan habere sirayla dener: birincil, devlet, koklu, diger."""
    n = 0
    for h in haberler:
        if n >= sinir:
            break
        g = h.get("gorsel") or ""
        if g and not any(x in g.lower() for x in AJANS):
            continue
        for link in _aday_linkler(h):
            yeni = og_gorsel(link)
            if yeni:
                h["gorsel"] = yeni
                n += 1
                break
    return haberler


def slug(link):
    return hashlib.sha1((link or "").encode()).hexdigest()[:10]


def kumele(aday):
    """Ayni olayi anlatan haberleri tek habere indirger, kaynaklari birlestirir."""
    for h in aday:
        t = h.get("tarih")
        if t is not None and t.tzinfo is None:
            h["tarih"] = t.replace(tzinfo=timezone.utc)
    kumeler = []
    for h in sorted(aday, key=puan, reverse=True):
        for k in kumeler:
            if benzer(h["baslik"], k["baslik"]):
                k["kaynaklar"].append(h["kaynak"])
                k["linkler"].append(h["link"])
                k.setdefault("kaynak_ozetleri", []).append(
                    {"kaynak": h["kaynak"], "ozet": h.get("ozet", ""), "link": h["link"]})
                if h.get("ozet") and len(k["ozet"]) < 300:
                    if h["ozet"][:50].lower() not in k["ozet"].lower():
                        k["ozet"] = (k["ozet"] + " " + h["ozet"]).strip()[:420]
                k["gorsel"] = k["gorsel"] or h.get("gorsel", "")
                if h.get("tarih") and (not k.get("tarih") or h["tarih"] > k["tarih"]):
                    k["tarih"] = h["tarih"]
                break
        else:
            kumeler.append({**h, "kaynaklar": [h["kaynak"]], "linkler": [h["link"]],
                            "kaynak_ozetleri": [{"kaynak": h["kaynak"], "ozet": h.get("ozet", ""),
                                                 "link": h["link"]}],
                            "slug": slug(h["link"])})
    for k in kumeler:
        k["kaynak_sayisi"] = len(set(k["kaynaklar"]))
        k["puan"] = puan(k) + 8 * min(2, k["kaynak_sayisi"] - 1)
    return kumeler


def _esles(h, kelimeler, sadece_baslik=False):
    metin = h.get("baslik", "") if sadece_baslik else (h.get("baslik", "") + " " + h.get("ozet", ""))
    metin = metin.lower()
    kelimeler = [k.lower() for k in kelimeler]
    return any(t.startswith(k) for t in re.findall(r"\w+", metin) for k in kelimeler)


def _bolum_sec(b, havuz, kullanilan, anahtar, adet=1):
    kalan = [h for h in havuz if h["link"] not in kullanilan]
    if b.get("kategori"):
        g = [h for h in kalan if h.get("kategori") == b["kategori"]]
        if b["kategori"] == "gundem":
            g = [h for h in g if not any(x in h["link"] for x in ("/magazin/", "/kelebek/", "/dunya/"))]
        f = b.get("filtre") or (g[0].get("filtre") if g else None)
        if f == "yz":
            g = [h for h in g if yz_mi(h)]
        elif f == "spor":
            g = [h for h in g if _esles(h, SPOR_K)]
        elif f == "magazin":
            g = [h for h in g if _esles(h, MAGAZIN_K, sadece_baslik=True)]
        g.sort(key=anahtar, reverse=True)
        return g[:adet]
    kalan.sort(key=anahtar, reverse=True)
    kural = b.get("kural")
    if kural == "eglenceli":
        m = [h for h in kalan if _esles(h, EGLENCELI)]
        return (m or kalan)[:adet]
    if kural == "ilginc":
        m = [h for h in kalan if _esles(h, ILGINC)]
        return (m or kalan)[:adet]
    return kalan[:adet]


def sec(kayitlar, ulke, limit=None, bas=None, bit=None):
    izinli = set()
    for _, _, k in kaynak_listesi(ulke):
        h = urllib.parse.urlparse(k["url"]).hostname or ""
        for v in {h, h[6:] if h.startswith("feeds.") else h, h.replace("bbci.", "bbc.")}:
            izinli.add(kok_alan(v))

    turkce = ulke.get("dil") == "tr"
    aday = [h for h in kayitlar
            if link_gecerli(h["link"], izinli) and uygun_mu(h)
            and (not turkce or dil_uygun(h))]

    anahtar = lambda h: puan(h, bas, bit)
    tekil = kumele(aday)
    tekil.sort(key=anahtar, reverse=True)

    kullanilan = set()
    sonuc = []
    adet = ulke.get("bolum_limit", 10)
    for b in ulke.get("bolumler", []):
        n = 1 if b["ad"] == "MANŞET" else adet
        secilenler = _bolum_sec(b, tekil, kullanilan, anahtar, n)
        if b["ad"] != "MANŞET" and len(secilenler) < 3:
            alinan = {x["link"] for x in secilenler}
            ek = [h for h in tekil if h["link"] not in kullanilan and h["link"] not in alinan]
            if b.get("kategori") == "dunya-spor":
                ek = [h for h in ek if _esles(h, SPOR_K)]
            secilenler = secilenler + ek[:3 - len(secilenler)]
        if not secilenler and b["ad"] == "MANŞET":
            secilenler = sorted([x for x in tekil if x["link"] not in kullanilan],
                                key=anahtar, reverse=True)[:1]
        for h in secilenler:
            kullanilan.add(h["link"])
            x = dict(h)
            x["bolum"] = b["ad"]
            sonuc.append(x)

    if limit:
        sonuc = sonuc[:limit]
    return sonuc


def pencere(ulke, mod):
    tz = ZoneInfo(ulke.get("saat_dilimi", "Europe/Istanbul"))
    n = datetime.now(tz)
    if mod != "gece":
        return datetime.now(timezone.utc) - timedelta(hours=24), None
    bit = n.replace(hour=8, minute=0, second=0, microsecond=0)
    if n < bit:
        bit -= timedelta(days=1)
    bas = bit - timedelta(hours=ulke.get("pencere_saat", 20))
    return bas.astimezone(timezone.utc), bit.astimezone(timezone.utc)


DILIMLER = {"08": (0, 8), "12": (8, 12), "19": (12, 19), "24": (19, 24)}


def pencere_dilim(ulke, dilim, gun=None):
    """Bulten diliminin (bas, bit) araligi; UTC dondurur."""
    tz = ZoneInfo(ulke.get("saat_dilimi", "Europe/Istanbul"))
    if gun is None:
        n = datetime.now(tz)
        if dilim == "24":
            gun = n.date() if n.hour >= 8 else n.date() - timedelta(days=1)
        else:
            gun = n.date()
    elif isinstance(gun, str):
        gun = date.fromisoformat(gun)
    bas_saat, bit_saat = DILIMLER[dilim]
    bas = datetime.combine(gun, time(bas_saat), tz)
    bit = datetime.combine(gun, time(0), tz) + timedelta(hours=bit_saat)
    return bas.astimezone(timezone.utc), bit.astimezone(timezone.utc)


def bolum_listesi(secilen, ulke):
    """Bulteni bolum bolum dondurur: (giris metni, [{ad, metin}, ...])."""
    tz = ZoneInfo(ulke.get("saat_dilimi", "Europe/Istanbul"))
    n = datetime.now(tz)
    aylar = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
             "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
    giris = f"<b>Günaydın. {n.day} {aylar[n.month - 1]} — {len(secilen)} haber</b>"
    bolumler = []
    for i, h in enumerate(secilen, 1):
        kaynak = f'<a href="{html.escape(h["link"], quote=True)}">Kaynak: {kacis(h["kaynak"])}</a>'
        icerik = kacis(kisalt(h["ozet"])) if h.get("ozet") else ""
        metin = (f"<b>{h.get('bolum') or ''}</b>\n"
                 f"<b>{i}. {kacis(h['baslik'])}</b>\n"
                 f"<blockquote expandable>{icerik + chr(10) if icerik else ''}{kaynak}</blockquote>")
        bolumler.append({"ad": h.get("bolum") or "", "metin": metin})
    return giris, bolumler


def tek_mesaj(secilen, ulke):
    """Tek mesaj: gorunen manset basligi, katlanir blokta tum bolumler."""
    if not secilen:
        return ""
    manset = secilen[0]

    def kur(kisa):
        govde = []
        if manset.get("ozet") and kisa:
            govde.append(kacis(kisalt(manset["ozet"], 160)))
        govde.append(f'<a href="{html.escape(manset["link"], quote=True)}">'
                     f'Kaynak: {kacis(manset["kaynak"])}</a>')
        for i, h in enumerate(secilen[1:], 2):
            parca = f"<b>{h.get('bolum') or ''}</b>\n<b>{i}. {kacis(h['baslik'])}</b>"
            if kisa and h.get("ozet"):
                parca += "\n" + kacis(kisalt(h["ozet"], 120))
            parca += (f'\n<a href="{html.escape(h["link"], quote=True)}">'
                      f'Kaynak: {kacis(h["kaynak"])}</a>')
            govde.append(parca)
        return (f"<b>{kacis(manset['baslik'])}</b>\n"
                f"<blockquote expandable>{chr(10).join(govde)}</blockquote>")

    url = f"{ulke.get('domain', '')}/bulten/{datetime.now():%Y-%m-%d}/"
    metin = (f"<b>{kacis(manset['baslik'])}</b>\n"
             f"<blockquote expandable>{kacis(kisalt(manset.get('ozet', ''), 200))}\n"
             f'<a href="{html.escape(manset["link"], quote=True)}">Kaynak: {kacis(manset["kaynak"])}</a>'
             f"</blockquote>\n"
             f'<a href="{url}">Sizin için seçtiğimiz {len(secilen)} haber →</a>')
    return metin[:4096]


def bulten_metni(secilen, ulke):
    tz = ZoneInfo(ulke.get("saat_dilimi", "Europe/Istanbul"))
    n = datetime.now(tz)
    aylar = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
             "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
    return tek_mesaj(secilen, ulke)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ulke", default="tr")
    ap.add_argument("--limit", type=int, default=None)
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
