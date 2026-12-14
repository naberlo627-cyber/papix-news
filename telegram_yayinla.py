#!/usr/bin/env python3
"""Bulteni Telegram kanalina gonderir.

Kullanim:
  export TELEGRAM_BOT_TOKEN="123:ABC..."
  export TELEGRAM_CHAT_ID="@kanal_adi"      # veya -1001234567890
  python3 telegram_yayinla.py bulten.txt

Token ve kanal id'yi koda yazmayin; ortam degiskeni olarak verin.
"""
import os
import sys
import json
import urllib.request
import urllib.error

LIMIT = 4000  # Telegram siniri 4096; guvenli pay birakiyoruz


def yukle_env(yol=None):
    """Ortam degiskenlerini dosyadan yukler (mevcutlari ezmez)."""
    adaylar = [yol] if yol else [os.environ.get("PAPIX_ENV"),
                                 os.path.expanduser("~/.papix/env"), ".env"]
    yol = next((a for a in adaylar if a and os.path.exists(a)), None)
    if not yol:
        return
    for satir in open(yol, encoding="utf-8"):
        satir = satir.strip()
        if not satir or satir.startswith("#") or "=" not in satir:
            continue
        k, v = satir.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


def chunk(text, size=LIMIT):
    """Uzun metni satir sinirlarina saygi duyarak boler."""
    parts, buf = [], ""
    for line in text.splitlines(keepends=True):
        if len(buf) + len(line) > size:
            parts.append(buf)
            buf = ""
        buf += line
    if buf:
        parts.append(buf)
    return parts


def send(token, chat_id, text, thread=None):
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    govde = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    if thread:
        govde["message_thread_id"] = int(thread)
    body = json.dumps(govde).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return {"ok": False, "error": e.read().decode("utf-8", "replace"), "status": e.code}


def main():
    yukle_env()
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID yok — gönderim atlandı.")
        return
    if len(sys.argv) < 2:
        sys.exit("Kullanim: python3 telegram_yayinla.py bulten.txt")

    text = open(sys.argv[1], encoding="utf-8").read().strip()
    if not text:
        sys.exit("Dosya bos.")

    for i, part in enumerate(chunk(text), 1):
        res = send(token, chat_id, part)
        if not res.get("ok"):
            sys.exit(f"Gonderilemedi (parca {i}): {res}")
        print(f"gonderildi: parca {i}/{len(chunk(text))}")


if __name__ == "__main__":
    main()
