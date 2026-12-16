#!/usr/bin/env python3
"""Haber metnini yapay zeka ile yeniden yazar (ucretsiz kota).

GEMINI_API_KEY ortam degiskeni yoksa sessizce atlar; metin yine uretilir.
"""
import json
import os
import sqlite3
import time
import urllib.error
import urllib.request
from datetime import datetime

MODEL = "gemini-2.0-flash"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"

KURAL = """Sen Papix News'in editörüsün. SADECE aşağıdaki kaynak özetlerinden haber metni yaz.

Yapı (her paragraf tek konu):
1. Ne oldu: kim, ne, nerede, ne zaman.
2. Ayrıntı: kaynaktaki sayı, isim, açıklama.
3. Neden önemli: haberin etkisi, kaynaktan çıkarılabildiği kadar.
4. Şu an bilinen: kısa özet; eksikler açıkça yazılır.

Kurallar:
- 200-300 kelime, sade Türkçe, kısa cümleler.
- Sadece kaynakta yazan bilgiyi kullan. Kaynakta olmayan isim, kurum, rakam,
  söz, tepki EKLEME.
- Genel atıf YASAK: "yetkililer", "uzmanlar", "muhalefet", "iktidar".
- Emin olmadığın sayıyı yazma.
- Eksik bilgiyi "kaynakta yok" diye yazma. Doğal cümleyle geç:
  "Bu bilgi şu an için mevcut değil", "Henüz açıklanmadı", "Ayrıntı paylaşılmadı".
- "kaynak", "kaynakta", "haberde" kelimelerini kullanma; gazeteci gibi yaz.
- Abartı, sıfat yığını, tıklama tuzağı yok.
- Yayın adı verme: "Hürriyet'e göre", "BBC Türkçe'ye göre" gibi ifadeler YASAK.
  Yerine "Gelen bilgilere göre", "Açıklamada", "Haberlerde" yaz.
- Başlık yazma, sadece metni döndür."""

def _cagri(api_key, istem, zaman=40):
    govde = json.dumps({
        "contents": [{"parts": [{"text": istem}]}],
        "generationConfig": {"temperature": 0.3, "maxOutputTokens": 900},
    }).encode("utf-8")
    req = urllib.request.Request(f"{URL}?key={api_key}", data=govde,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=zaman) as r:
        veri = json.loads(r.read().decode("utf-8"))
    return veri["candidates"][0]["content"]["parts"][0]["text"].strip()


UYDURMA = ("iktidar yetkilileri", "muhalefet partileri", "hükümet yetkilileri",
           "bakanlık sözcüsü", "yetkili makamlar", "uzmanlar uyarıyor",
           "uzmanlar", "yetkililer", "kamuoyu")


def denetle(metin, kaynak):
    """Kaynakta olmayan genel atif iceren paragraflari atar."""
    kaynak = kaynak.lower()
    tutulan = []
    for p in [x.strip() for x in metin.split("\n") if x.strip()]:
        if any(u in p.lower() and u not in kaynak for u in UYDURMA):
            continue
        tutulan.append(p)
    return "\n\n".join(tutulan)


def baglan(db="papix.db"):
    con = sqlite3.connect(db, timeout=30)
    con.execute("""CREATE TABLE IF NOT EXISTS ai(slug TEXT PRIMARY KEY, metin TEXT, eklendi TEXT)""")
    con.commit()
    return con


def _anahtarlar():
    ham = (os.environ.get("GROQ_API_KEYS") or os.environ.get("GROQ_API_KEY") or "")
    return [k.strip() for k in ham.split(",") if k.strip()]


def _liste(ad):
    return [k.strip() for k in (os.environ.get(ad) or "").split(",") if k.strip()]


def _saglayicilar():
    """(taban, model, anahtarlar) listesi; sirayla denenir."""
    out = []
    if _liste("GEMINI_API_KEYS") or _liste("GEMINI_API_KEY"):
        out.append(("https://generativelanguage.googleapis.com/v1beta/openai",
                    os.environ.get("GEMINI_MODEL", "gemini-2.0-flash"),
                    _liste("GEMINI_API_KEYS") or _liste("GEMINI_API_KEY")))
    if _anahtarlar():
        out.append(("https://api.groq.com/openai/v1",
                    os.environ.get("GROQ_MODEL", "qwen/qwen3.8-27b"), _anahtarlar()))
    if _liste("AI_API_KEY"):
        out.append((os.environ.get("AI_BASE_URL", "").rstrip("/") or
                    "https://evren-llmapi.ssyz.org.tr/v1",
                    os.environ.get("AI_MODEL", "evren"), _liste("AI_API_KEY")))
    return out


def _openai_uyumlu(istem):
    """Saglayici havuzu: biri tukenirse digerine gecer."""
    for taban, model, anahtarlar in _saglayicilar():
        for anahtar in anahtarlar:
            try:
                metin = _tek_istek(taban, model, anahtar, istem)
                if metin:
                    return metin
            except Exception:
                continue
    return None


def _tek_istek(taban, model, anahtar, istem):
    istek = {
        "model": model,
        "messages": [{"role": "user", "content": istem}],
        "temperature": 0.3,
        "max_tokens": 1400,
    }
    if "gpt-oss" in model:
        istek["reasoning_effort"] = "low"
    govde = json.dumps(istek).encode("utf-8")
    for deneme in range(2):
        req = urllib.request.Request(f"{taban}/chat/completions", data=govde,
                                     headers={"Content-Type": "application/json",
                                              "User-Agent": "papixnews/1.0",
                                              "Authorization": f"Bearer {anahtar}"})
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                veri = json.loads(r.read().decode("utf-8"))
            return veri["choices"][0]["message"]["content"].strip()
        except urllib.error.HTTPError as e:
            if e.code != 429 or deneme == 1:
                raise
            time.sleep(15)
    return None


def yaz(con, b):
    """Haber icin yapay zeka metni; yoksa None."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key and not _saglayicilar():
        return None
    row = con.execute("SELECT metin FROM ai WHERE slug=?", (b["slug"],)).fetchone()
    if row:
        return row[0]
    kaynaklar = b.get("kaynak_ozetleri") or []
    ozetler = "\n".join(f"- {k['kaynak']}: {k['ozet']}" for k in kaynaklar if k.get("ozet"))
    if not ozetler:
        ozetler = f"- {b['kaynak']}: {b.get('ozet', '')}"
    tam = (b.get("metin") or "").strip()
    kaynak_blok = ozetler
    if tam:
        kaynak_blok += "\n\nKAYNAK METNİ (buradan ayrıntı alabilirsin):\n" + tam[:4000]
    istem = f"{KURAL}\n\nBAŞLIK: {b['baslik']}\n\nKAYNAK ÖZETLERİ:\n{kaynak_blok}"
    try:
        metin = _cagri(api_key, istem) if api_key else _openai_uyumlu(istem)
    except urllib.error.HTTPError as e:
        print(f"ai hata {e.code}: {e.read().decode('utf-8', 'replace')[:120]}")
        return None
    except Exception as e:
        print(f"ai hata: {e}")
        return None
    metin = denetle(metin, kaynak_blok)
    con.execute("INSERT OR REPLACE INTO ai(slug,metin,eklendi) VALUES(?,?,?)",
                (b["slug"], metin, datetime.now().isoformat(timespec="seconds")))
    con.commit()
    return metin
