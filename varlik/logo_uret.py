#!/usr/bin/env python3
"""Papix News kelime markasi + favicon.

Playfair Display ile dizilir; harf ciftleri elle ayarlanir, 4x cizilip kucultulur.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

KOK = Path(__file__).resolve().parent
CIKTI = KOK.parent / "site"

S = 4
BOYUT = 34 * S
SIYAH = (17, 17, 17, 255)
KIRMIZI = (224, 67, 31, 255)

# murekkep kutulari arasinda birakilacak bosluk (em)
HEDEF = 0.020


def yazi_tipi(dosya, agirlik, boyut):
    f = ImageFont.truetype(str(KOK / "font" / dosya), boyut)
    try:
        f.set_variation_by_name(agirlik)
    except Exception:
        pass
    return f


def kelime(font, metin, boyut, hedef=HEDEF):
    """Harf harf dizilis; aralik murekkep kutularindan olculur."""
    parcalar, kalem = [], 0.0
    for i, h in enumerate(metin):
        if i:
            onceki = metin[i - 1]
            dogal = (font.getlength(onceki) + font.getbbox(h)[0]
                     - font.getbbox(onceki)[2])
            kalem += hedef * boyut - dogal
        parcalar.append((h, kalem))
        kalem += font.getlength(h)
    return parcalar, kalem


def uret(cikti, yukseklik_px=None, italik=False, olcek=0.9, agirlik="Bold"):
    d1 = yazi_tipi("Playfair.ttf", agirlik, BOYUT)
    d2 = yazi_tipi("Playfair-Italic.ttf" if italik else "Playfair.ttf", agirlik, int(BOYUT * olcek))
    p1, g1 = kelime(d1, "Papix", BOYUT)
    p2, g2 = kelime(d2, "News", int(BOYUT * olcek))
    bosluk = 0.24 * BOYUT
    toplam = g1 + bosluk + g2

    yukari, asagi = d1.getmetrics()
    pay = 0.08 * BOYUT
    tuval = Image.new("RGBA", (int(toplam + pay * 2), int(yukari + asagi + pay * 2)), (0, 0, 0, 0))
    ciz = ImageDraw.Draw(tuval)
    taban = pay + yukari

    for h, x in p1:
        ciz.text((pay + x, taban), h, font=d1, fill=SIYAH, anchor="ls")
    for h, x in p2:
        ciz.text((pay + g1 + bosluk + x, taban), h, font=d2, fill=KIRMIZI, anchor="ls")

    kutu = tuval.getbbox()
    if kutu:
        b = int(pay * 0.4)
        tuval = tuval.crop((max(0, kutu[0] - b), max(0, kutu[1] - b),
                            min(tuval.width, kutu[2] + b), min(tuval.height, kutu[3] + b)))

    if yukseklik_px:
        o = yukseklik_px / tuval.height
        tuval = tuval.resize((max(1, int(tuval.width * o)), yukseklik_px), Image.LANCZOS)
    else:
        tuval = tuval.resize((tuval.width // S, tuval.height // S), Image.LANCZOS)

    hedef = CIKTI / cikti
    hedef.parent.mkdir(parents=True, exist_ok=True)
    tuval.save(hedef)
    return hedef


def favicon():
    kutu = Image.new("RGBA", (256, 256), KIRMIZI)
    ciz = ImageDraw.Draw(kutu)
    f = yazi_tipi("Playfair.ttf", "Black", 190)
    ciz.text((128, 136), "P", font=f, fill=(255, 255, 255, 255), anchor="mm")
    kutu.save(CIKTI / "favicon.png")


if __name__ == "__main__":
    print(uret("logo.png", yukseklik_px=28))
    print(uret("logo@2x.png", yukseklik_px=56))
    favicon()
