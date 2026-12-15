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

KURAL = """Sen Papix News'in editörüsün. SADECE aşağıdaki kaynak özetlerini kullanarak haber metni yaz.

Kurallar:
- 3-5 paragraf, 250-350 kelime, sade Türkçe, kısa cümleler.
- Sadece kaynakta yazan bilgiyi kullan. Kaynakta olmayan isim, kurum, rakam, söz, tepki EKLEME.
- Kaynakta görüş yoksa görüş yazma. "iktidar yetkilileri", "muhalefet partileri",
  "bakanlık sözcüsü" gibi genel atıflar YASAK.
- Emin olmadığın sayıyı yazma. Bilgi eksikse "Ayrıntılar henüz netleşmedi" yaz.
- Abartı, duygu yüklü sıfat, tıklama tuzağı yok.
- Kaynağa atıf yaparken "Hürriyet'e göre" gibi açık yaz.
- Son paragrafta "Şu an bilinen" diye özetle.
- Sadece metni döndür, başlık ekleme."""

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
           "bakanlık sözcüsü", "yetkili makamlar", "uzmanlar uyarıyor")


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
    ham = (os.environ.get("GROQ_API_KEYS") or os.environ.get("AI_API_KEY")
           or os.environ.get("GROQ_API_KEY") or "")
    return [k.strip() for k in ham.split(",") if k.strip()]


def _openai_uyumlu(istem):
    """OpenAI uyumlu uc nokta; anahtar havuzu sirayla denenir."""
    anahtarlar = _anahtarlar()
    if not anahtarlar:
        return None
    for anahtar in anahtarlar:
        try:
            metin = _tek_istek(anahtar, istem)
            if metin:
                return metin
        except Exception:
            continue
    return None


def _tek_istek(anahtar, istem):
    taban = os.environ.get("AI_BASE_URL", "").rstrip("/")
    model = os.environ.get("AI_MODEL", "")
    if not taban:
        if anahtar.startswith("gsk_"):
            taban, model = "https://api.groq.com/openai/v1", model or "qwen/qwen3.8-27b"
        elif anahtar.startswith("sk-"):
            taban, model = "https://api.openai.com/v1", model or "gpt-4o-mini"
        else:
            taban, model = "https://evren-llmapi.ssyz.org.tr/v1", model or "evren"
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
    if not api_key and not _anahtarlar():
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
