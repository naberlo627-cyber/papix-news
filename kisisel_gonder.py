#!/usr/bin/env python3
"""Kisisel bulten gonderimi: her kullaniciya sadece sectigi alanlar.

Kullanim:
  python3 kisisel_gonder.py --kuru        # gonderim yok, ornek bas
  python3 kisisel_gonder.py               # herkese gonder
"""
import argparse
import html
import json
import os
import sqlite3
import sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import telegram_yayinla as tg

DB = "papix.db"


def paket_oku(ulke, gun=None):
    gun = gun or date.today().isoformat()
    yol = Path(f"out/bolumler-{gun}-{ulke}.json")
    if not yol.exists():
        sys.exit(f"Paket yok: {yol}")
    return json.loads(yol.read_text(encoding="utf-8"))


def mesaj_listesi(paket, secili):
    """Kullaniciya gidecek mesajlari bolum bolum dondurur."""
    bolumler = [b for b in paket["bolumler"] if b["bolum"] in secili]
    if not bolumler:
        return []
    sira = {b["bolum"]: i for i, b in enumerate(paket["bolumler"])}
    manset = next((b for b in bolumler if b["bolum"] == "MANŞET"), None)
    if manset is None:
        manset = min(bolumler, key=lambda b: sira.get(b["bolum"], 99))
    geri = sorted([b for b in bolumler if b is not manset], key=lambda b: sira.get(b["bolum"], 99))
    liste = [manset] + geri

    aylar = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
             "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
    n = datetime.now(ZoneInfo("Europe/Istanbul"))
    giris = f"<b>Günaydın. {n.day} {aylar[n.month - 1]} — {len(liste)} haber</b>"
    mesajlar = [giris]
    for i, b in enumerate(liste, 1):
        etiket = b["bolum"]
        if i == 1:
            ek = b.get("kategori_ad") or ""
            etiket = f"MANŞET · {ek}" if ek else "MANŞET"
        icerik = html.escape(b["ozet"][:240].rsplit(" ", 1)[0] + "…", quote=False) if b.get("ozet") else ""
        kaynak = f'<a href="{html.escape(b["link"], quote=True)}">Kaynak: {html.escape(b["kaynak"], quote=False)}</a>'
        mesajlar.append(
            f"<b>{etiket}</b>\n"
            f"<b>{i}. {html.escape(b['baslik'], quote=False)}</b>\n"
            f"<blockquote expandable>{icerik + chr(10) if icerik else ''}{kaynak}</blockquote>"
        )
    return mesajlar


def mesaj_olustur(paket, secili, saat="08:00"):
    bolumler = [b for b in paket["bolumler"] if b["bolum"] in secili]
    if not bolumler:
        return ""
    sira = {b["bolum"]: i for i, b in enumerate(paket["bolumler"])}
    manset = next((b for b in bolumler if b["bolum"] == "MANŞET"), None)
    if manset is None:
        manset = min(bolumler, key=lambda b: sira.get(b["bolum"], 99))
    geri = sorted([b for b in bolumler if b is not manset], key=lambda b: sira.get(b["bolum"], 99))
    liste = [manset] + geri

    aylar = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
             "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
    n = datetime.now(ZoneInfo("Europe/Istanbul"))
    satirlar = [f"<b>Günaydın. {n.day} {aylar[n.month - 1]} — {len(liste)} haber</b>", ""]
    for i, b in enumerate(liste, 1):
        etiket = b["bolum"]
        if i == 1:
            ek = b.get("kategori_ad") or ""
            etiket = f"MANŞET · {ek}" if ek else "MANŞET"
        satirlar.append(f"<b>{etiket}</b>")
        satirlar.append(f"<b>{i}. {html.escape(b['baslik'], quote=False)}</b>")
        if b.get("ozet"):
            satirlar.append(html.escape(b["ozet"][:240].rsplit(" ", 1)[0] + "…", quote=False))
        satirlar.append(f'<a href="{html.escape(b["link"], quote=True)}">Kaynak: {html.escape(b["kaynak"], quote=False)}</a>')
        satirlar.append("")
    satirlar.append("<i>Papix News · alanlarını /ayarlar ile değiştir</i>")
    return "\n".join(satirlar)


def kullanicilar(con):
    con.execute("""CREATE TABLE IF NOT EXISTS kullanici(
        id INTEGER PRIMARY KEY, ad TEXT, dil TEXT, katilma TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS tercih(
        id INTEGER PRIMARY KEY, kullanici INTEGER, bolum TEXT, acik INTEGER,
        UNIQUE(kullanici, bolum))""")
    con.commit()
    for kid, ad in con.execute("SELECT id, ad FROM kullanici"):
        acik = {b for b, a in con.execute(
            "SELECT bolum, acik FROM tercih WHERE kullanici=?", (kid,)) if a}
        yield kid, ad, acik


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ulke", default="tr")
    ap.add_argument("--gun")
    ap.add_argument("--kuru", action="store_true")
    a = ap.parse_args()

    tg.yukle_env()
    paket = paket_oku(a.ulke, a.gun)
    tumu = {b["bolum"] for b in paket["bolumler"]}

    if a.kuru:
        print(mesaj_olustur(paket, tumu))
        return

    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        sys.exit("TELEGRAM_BOT_TOKEN yok")

    con = sqlite3.connect(DB, timeout=30)
    gonderilen = hata = 0
    for kid, ad, secili in kullanicilar(con):
        mesajlar = mesaj_listesi(paket, secili or tumu)
        if not mesajlar:
            continue
        ok = True
        for parca in mesajlar:
            res = tg.send(token, kid, parca)
            if not res.get("ok"):
                ok = False
                break
        if ok:
            gonderilen += 1
        else:
            hata += 1
            print(f"hata: {kid} {res.get('error', '')[:120]}")
    print(f"gonderilen: {gonderilen}, hata: {hata}")


if __name__ == "__main__":
    main()
