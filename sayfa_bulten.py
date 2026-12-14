#!/usr/bin/env python3
"""Gunluk bulten sayfasi: tum haberler tek sayfada."""
import html
import json
import sys
from datetime import date, datetime
from pathlib import Path

ULKELER = {c["kod"]: c for c in json.loads(Path("ulkeler.json").read_text(encoding="utf-8"))}
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
         "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
:root{--paper:#F7F4EC;--ink:#14110E;--muted:#6B6357;--accent:#E0431F;--line:rgba(20,17,14,.16)}
body{background:var(--paper);color:var(--ink);line-height:1.5;
font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
background-image:radial-gradient(circle at 85% 0%,rgba(224,67,31,.07),transparent 45%)}
.wrap{max-width:720px;margin:0 auto;padding:0 22px 60px}
header{border-bottom:1px solid var(--line);margin-bottom:34px}
.bar{display:flex;align-items:center;justify-content:space-between;height:62px}
.brand{display:flex;align-items:center;gap:9px;font-weight:700;font-size:15px;letter-spacing:-.02em;text-decoration:none;color:var(--ink)}
.brand b{color:var(--accent)}
.dot{width:9px;height:9px;border-radius:50%;background:var(--accent)}
.date{font-size:12px;letter-spacing:.16em;text-transform:uppercase;color:var(--accent);margin:30px 0 8px}
h1{font-family:Georgia,serif;font-weight:400;font-size:clamp(28px,5vw,42px);line-height:1.08;letter-spacing:-.02em;margin-bottom:26px}
h1 a{color:var(--ink);text-decoration:none}
h1 a:hover{color:var(--accent)}
.manset{border-bottom:1px solid var(--line);padding-bottom:26px;margin-bottom:30px}
.manset p{color:var(--muted);font-size:16px;margin-top:10px}
h2{font-size:11px;letter-spacing:.2em;text-transform:uppercase;color:var(--accent);margin:30px 0 12px;
padding-top:16px;border-top:1px solid var(--line)}
.item{padding:12px 0;border-bottom:1px solid rgba(20,17,14,.08)}
.item a{color:var(--ink);text-decoration:none;font-weight:600;font-size:16.5px;line-height:1.35;display:block}
.item a:hover{color:var(--accent)}
.item p{color:var(--muted);font-size:14px;margin-top:5px}
.src{font-size:12px;color:var(--muted);margin-top:4px;display:block}
footer{margin-top:44px;padding-top:20px;border-top:1px solid var(--line);color:var(--muted);font-size:13px}
footer a{color:var(--accent);text-decoration:none}
"""


def sayfa(paket, ulke):
    d = datetime.fromisoformat(paket["gun"])
    bolumler = paket["bolumler"]
    manset = bolumler[0] if bolumler else None
    gruplar = {}
    for b in bolumler:
        gruplar.setdefault(b["bolum"], []).append(b)

    parca = [f"""<!DOCTYPE html><html lang="{ulke['dil']}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Papix News — {d.day} {AYLAR[d.month - 1]} bülteni</title>
<meta name="description" content="{len(bolumler)} haber: Türkiye, dünya, ekonomi, spor, magazin, yapay zekâ.">
<link rel="canonical" href="{ulke['domain']}/bulten/{paket['gun']}/">
<style>{CSS}</style></head><body><div class="wrap">
<header><div class="bar"><a class="brand" href="{ulke['domain']}/"><span class="dot"></span>Papix <b>News</b></a>
<span class="date">{d.day} {AYLAR[d.month - 1]} {d.year}</span></div></header>"""]

    if manset:
        parca.append(f"""<div class="date">Manşet</div>
<h1><a href="{html.escape(manset['link'])}">{html.escape(manset['baslik'])}</a></h1>
<div class="manset"><p>{html.escape(manset.get('ozet') or '')}</p>
<span class="src">Kaynak: {html.escape(manset['kaynak'])}</span></div>""")

    for bolum, items in gruplar.items():
        if bolum == "MANŞET":
            continue
        parca.append(f"<h2>{html.escape(bolum)}</h2>")
        for b in items:
            parca.append(f"""<div class="item"><a href="{html.escape(b['link'])}">{html.escape(b['baslik'])}</a>
<p>{html.escape(b.get('ozet') or '')}</p><span class="src">Kaynak: {html.escape(b['kaynak'])}</span></div>""")

    parca.append(f"""<footer>Papix News · her sabah 08:00 · <a href="{ulke['domain']}/">papixnews</a></footer>
</div></body></html>""")
    return "\n".join(parca)


def yaz(ulke_kod, gun=None):
    gun = gun or date.today().isoformat()
    ulke = ULKELER[ulke_kod]
    yol = Path(f"out/bolumler-{gun}-{ulke_kod}.json")
    if not yol.exists():
        return None
    paket = json.loads(yol.read_text(encoding="utf-8"))
    hedef = Path(f"site/bulten/{gun}")
    hedef.mkdir(parents=True, exist_ok=True)
    icerik = sayfa(paket, ulke)
    (hedef / f"{ulke_kod}.html").write_text(icerik, encoding="utf-8")
    if ulke_kod == "tr":
        (hedef / "index.html").write_text(icerik, encoding="utf-8")
    return hedef


def main():
    ulke_kod = sys.argv[1] if len(sys.argv) > 1 else "tr"
    gun = sys.argv[2] if len(sys.argv) > 2 else date.today().isoformat()
    hedef = yaz(ulke_kod, gun)
    if not hedef:
        sys.exit("Paket yok")
    print(f"yazildi: {hedef}")


if __name__ == "__main__":
    main()
