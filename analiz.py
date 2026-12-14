#!/usr/bin/env python3
"""Halkin aratma tarzi: Google onerileri + niyet siniflandirmasi (anahtarsiz)."""
import json
import re
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (compatible; PapixNews/1.0)"

NIYET = [
    ("nedir", ("nedir", "ne demek", "ne anlama", "açılımı", "anlamı")),
    ("ne zaman", ("ne zaman", "saat kaçta", "tarihi", "hangi gün")),
    ("nerede", ("nerede", "hangi il", "harita", "konum")),
    ("neden", ("neden", "niye", "sebebi", "yüzünden")),
    ("nasıl", ("nasıl", "yapılır", "kullanılır")),
    ("ne kadar", ("ne kadar", "kaç", "fiyat", "ücret", "maaş", "zam")),
    ("kim", ("kim", "kimdir", "kimler")),
    ("son dakika", ("son dakika", "canlı", "açıklama", "istifa", "ölü")),
    ("liste", ("listesi", "hangileri", "sıralama", "kaç tane")),
    ("hesaplama", ("hesaplama", "hesapla", "tablo")),
]


def oneriler(konu, adet=8):
    url = ("https://suggestqueries.google.com/complete/search?client=firefox"
           f"&hl=tr&gl=tr&q={urllib.parse.quote(konu)}")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        veri = json.loads(urllib.request.urlopen(req, timeout=10).read().decode("utf-8", "replace"))
    except Exception:
        return []
    return [s for s in veri[1] if s][:adet]


def niyet(s):
    d = s.lower()
    for ad, kelimeler in NIYET:
        if any(k in d for k in kelimeler):
            return ad
    return "genel"


DURAK = {"son", "dakika", "kritik", "önemli", "yeni", "büyük", "ilk", "dünya"}


def _sorgular(baslik):
    """Basligin ilk anlamli kelimeleri; arama onerisi icin."""
    kelimeler = [k for k in re.findall(r"\w+", baslik) if len(k) > 2 and k.lower() not in DURAK]
    return [" ".join(kelimeler[:3])] if kelimeler else []


def _ilgili(oneriler_listesi, baslik):
    """Oneri, basligin ilk anlamli kelimesini icermeli."""
    kelimeler = [k.lower() for k in re.findall(r"\w+", baslik)
                 if len(k) > 2 and k.lower() not in DURAK]
    if not kelimeler:
        return []
    kok = kelimeler[0][:5]
    return [o for o in oneriler_listesi if kok in o.lower()]


def analiz(baslik):
    on = []
    for sorgu in _sorgular(baslik):
        on = _ilgili(oneriler(sorgu), baslik)
        if len(on) > 2:
            break
    if not on:
        return {}
    sayac = {}
    for s in on:
        n = niyet(s)
        sayac[n] = sayac.get(n, 0) + 1
    sirali = sorted(sayac.items(), key=lambda x: -x[1])
    ozel = [(n, c) for n, c in sirali if n != "genel" and c >= 1]
    baskin = [n for n, c in (ozel or sirali)[:2]]
    if baskin and baskin != ["genel"]:
        ozet = "Halk en çok " + " ve ".join(f"“{b}”" for b in baskin) + " diye arıyor."
    else:
        ozet = "Aramalar konuya göre dağınık."
    return {"oneriler": on, "niyetler": dict(sirali), "ozet": ozet}


def uygula(paket, adet=None):
    for b in paket["bolumler"][:adet]:
        a = analiz(b["baslik"])
        if a:
            b["arama"] = a
    return paket
