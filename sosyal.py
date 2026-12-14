#!/usr/bin/env python3
"""Halk ne dedi: YouTube yorumlari ve Threads gonderileri (ucretsiz kotalar).

Anahtarlar yoksa sessizce atlar.
  YOUTUBE_API_KEY  - Google Cloud, YouTube Data API v3 (gunluk 10.000 birim)
  THREADS_TOKEN    - Meta Threads API erisim anahtari
"""
import html
import json
import os
import re
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (compatible; PapixNews/1.0)"


def _get(url, zaman=15):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=zaman) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def youtube_yorumlari(sorgu, adet=5):
    """Sorguya uygun videonun en begenilen yorumlari."""
    anahtar = os.environ.get("YOUTUBE_API_KEY", "").strip()
    if not anahtar:
        return []
    try:
        a = urllib.parse.quote(sorgu)
        v = _get(f"https://www.googleapis.com/youtube/v3/search?part=snippet&type=video"
                 f"&maxResults=1&q={a}&key={anahtar}")
        if not v.get("items"):
            return []
        vid = v["items"][0]["id"]["videoId"]
        y = _get(f"https://www.googleapis.com/youtube/v3/commentThreads?part=snippet"
                 f"&videoId={vid}&maxResults={adet}&order=relevance&key={anahtar}")
        out = []
        for it in y.get("items", []):
            s = it["snippet"]["topLevelComment"]["snippet"]
            out.append({"kaynak": "YouTube", "yazan": s.get("authorDisplayName", ""),
                        "metin": re.sub(r"\s+", " ", html.unescape(s.get("textDisplay", "")))[:280],
                        "begeni": s.get("likeCount", 0)})
        return out
    except Exception:
        return []


def reddit_gonderileri(sorgu, adet=5):
    """Reddit aramasi (ucretsiz OAuth uygulamasi gerekir)."""
    cid = os.environ.get("REDDIT_CLIENT_ID", "").strip()
    sec = os.environ.get("REDDIT_SECRET", "").strip()
    if not cid or not sec:
        return []
    try:
        import base64
        kimlik = base64.b64encode(f"{cid}:{sec}".encode()).decode()
        govde = urllib.parse.urlencode({"grant_type": "client_credentials"}).encode()
        req = urllib.request.Request("https://www.reddit.com/api/v1/access_token", data=govde,
                                     headers={"Authorization": f"Basic {kimlik}", "User-Agent": UA})
        tok = json.loads(urllib.request.urlopen(req, timeout=15).read())["access_token"]
        a = urllib.parse.quote(sorgu)
        req2 = urllib.request.Request(
            f"https://oauth.reddit.com/search?q={a}&sort=relevance&t=day&limit={adet}",
            headers={"Authorization": f"Bearer {tok}", "User-Agent": UA})
        d = json.loads(urllib.request.urlopen(req2, timeout=15).read())
        out = []
        for c in d.get("data", {}).get("children", []):
            p = c["data"]
            metin = (p.get("title") or "") + " — " + (p.get("selftext") or "")
            out.append({"kaynak": "Reddit", "yazan": "r/" + p.get("subreddit", ""),
                        "metin": re.sub(r"\s+", " ", metin)[:280], "begeni": p.get("score", 0)})
        return out
    except Exception:
        return []


def threads_gonderileri(sorgu, adet=5):
    """Threads'te konuya dair gonderiler."""
    token = os.environ.get("THREADS_TOKEN", "").strip()
    if not token:
        return []
    try:
        a = urllib.parse.quote(sorgu)
        v = _get(f"https://graph.threads.net/v1.0/threads/search?q={a}&limit={adet}"
                 f"&fields=text,username,like_count&access_token={token}")
        return [{"kaynak": "Threads", "yazan": "@" + (d.get("username") or ""),
                 "metin": (d.get("text") or "")[:280], "begeni": d.get("like_count", 0)}
                for d in v.get("data", [])]
    except Exception:
        return []


def ozetle(yorumlar, baslik):
    """Yorumlardan 'halk ne diyor' ozeti (yapay zeka varsa)."""
    if not yorumlar:
        return ""
    satirlar = "\n".join(f"- {y.get('yazan') or y.get('kaynak')}: {y['metin']}" for y in yorumlar[:8])
    istem = (f"Asagidaki yorumlardan halkin nabzini 3 cumlede ozetle. Taraf tutma, "
             f"kimseyi kotuleme, sadece egilimi yaz.\n\nHABER: {baslik}\n\nYORUMLAR:\n{satirlar}")
    try:
        import ai
        return ai._openai_uyumlu(istem) or ""
    except Exception:
        return ""


def halk(konu, adet=5):
    """Konuya dair halk yorumlari; hangi kaynak varsa."""
    out = []
    out += youtube_yorumlari(konu, adet)
    out += reddit_gonderileri(konu, adet)
    out += threads_gonderileri(konu, adet)
    out.sort(key=lambda x: x.get("begeni", 0), reverse=True)
    return out[:adet]
