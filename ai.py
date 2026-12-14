#!/usr/bin/env python3
"""Haber metnini yapay zeka ile yeniden yazar (ucretsiz kota).

GEMINI_API_KEY ortam degiskeni yoksa sessizce atlar; metin yine uretilir.
"""
import json
import os
import sqlite3
import urllib.error
import urllib.request
from datetime import datetime

MODEL = "gemini-2.0-flash"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"

KURAL = """Sen Papix News'in editörüsün. Aşağıdaki kaynak özetlerinden tarafsız bir haber metni yaz.

Kurallar:
- 3-5 paragraf, 250-400 kelime, sade Türkçe, kısa cümleler.
- Abartı, duygu yüklü sıfat, tıklama tuzağı yok.
- İktidar ve muhalefet görüşlerine eşit yer ver; bir tarafın sözü varsa diğerinin de olsun.
- Kaynağa atıf yaparken "Hürriyet'e göre" gibi açık yaz.
- Bilinmeyen bilgi uydurma. Emin olmadığın sayıyı yazma.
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


def baglan(db="papix.db"):
    con = sqlite3.connect(db, timeout=30)
    con.execute("""CREATE TABLE IF NOT EXISTS ai(slug TEXT PRIMARY KEY, metin TEXT, eklendi TEXT)""")
    con.commit()
    return con


def _openai_uyumlu(istem):
    """OpenAI uyumlu uc nokta (EVREN, Qwen, DeepSeek, Groq...)."""
    anahtar = os.environ.get("AI_API_KEY", "").strip()
    if not anahtar:
        return None
    taban = os.environ.get("AI_BASE_URL", "").rstrip("/")
    model = os.environ.get("AI_MODEL", "")
    if not taban:
        if anahtar.startswith("gsk_"):
            taban, model = "https://api.groq.com/openai/v1", model or "llama-3.3-70b-versatile"
        elif anahtar.startswith("sk-"):
            taban, model = "https://api.openai.com/v1", model or "gpt-4o-mini"
        else:
            taban, model = "https://evren-llmapi.ssyz.org.tr/v1", model or "evren"
    govde = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": istem}],
        "temperature": 0.3,
        "max_tokens": 900,
    }).encode("utf-8")
    req = urllib.request.Request(f"{taban}/chat/completions", data=govde,
                                 headers={"Content-Type": "application/json",
                                          "Authorization": f"Bearer {anahtar}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        veri = json.loads(r.read().decode("utf-8"))
    return veri["choices"][0]["message"]["content"].strip()


def yaz(con, b):
    """Haber icin yapay zeka metni; yoksa None."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key and not os.environ.get("AI_API_KEY", "").strip():
        return None
    row = con.execute("SELECT metin FROM ai WHERE slug=?", (b["slug"],)).fetchone()
    if row:
        return row[0]
    kaynaklar = b.get("kaynak_ozetleri") or []
    ozetler = "\n".join(f"- {k['kaynak']}: {k['ozet']}" for k in kaynaklar if k.get("ozet"))
    if not ozetler:
        ozetler = f"- {b['kaynak']}: {b.get('ozet', '')}"
    istem = f"{KURAL}\n\nBAŞLIK: {b['baslik']}\n\nKAYNAK ÖZETLERİ:\n{ozetler}"
    try:
        metin = _cagri(api_key, istem) if api_key else _openai_uyumlu(istem)
    except urllib.error.HTTPError as e:
        print(f"ai hata {e.code}: {e.read().decode('utf-8', 'replace')[:120]}")
        return None
    except Exception as e:
        print(f"ai hata: {e}")
        return None
    con.execute("INSERT OR REPLACE INTO ai(slug,metin,eklendi) VALUES(?,?,?)",
                (b["slug"], metin, datetime.now().isoformat(timespec="seconds")))
    con.commit()
    return metin
