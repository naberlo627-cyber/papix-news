#!/usr/bin/env python3
"""Gunluk bulten sayfasi: Apple News sadeliginde tum haberler."""
import html
import json
import sys
from datetime import date, datetime
from pathlib import Path

ULKELER = {c["kod"]: c for c in json.loads(Path("ulkeler.json").read_text(encoding="utf-8"))}
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
         "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
:root{--bg:#fff;--ink:#111;--muted:#6e6e73;--accent:#E0431F;--line:#e8e8ed}
html{-webkit-text-size-adjust:100%}
body{background:var(--bg);color:var(--ink);line-height:1.45;
font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
.wrap{max-width:680px;margin:0 auto;padding:0 20px 56px}
header{position:sticky;top:0;background:rgba(255,255,255,.94);backdrop-filter:saturate(180%) blur(14px);
border-bottom:1px solid var(--line);z-index:5}
.bar{display:flex;align-items:center;justify-content:space-between;height:52px;max-width:680px;margin:0 auto;padding:0 20px}
.brand{display:flex;align-items:center;gap:8px;font-weight:700;font-size:14px;letter-spacing:-.01em;
text-decoration:none;color:var(--ink)}
.brand b{color:var(--accent)}
.dot{width:7px;height:7px;border-radius:50%;background:var(--accent)}
.tarih{font-size:12px;color:var(--muted)}
.ust{padding:26px 0 18px;border-bottom:1px solid var(--line)}
.etiket{font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:600;margin-bottom:8px}
h1{font-family:Georgia,"Times New Roman",serif;font-weight:400;font-size:clamp(27px,6.2vw,40px);
line-height:1.1;letter-spacing:-.02em;margin-bottom:12px}
h1 a{color:var(--ink);text-decoration:none}
.ust p{color:var(--muted);font-size:15.5px;margin-bottom:10px}
.kaynak{font-size:12px;color:var(--muted)}
.gorsel{width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:10px;margin:14px 0 0;background:#f2f2f7;display:block}
h2{font-size:12px;letter-spacing:.13em;text-transform:uppercase;color:var(--accent);font-weight:700;
margin:34px 0 4px;padding-top:20px;border-top:1px solid var(--line)}
.liste{display:flex;flex-direction:column}
.haber{display:flex;gap:14px;align-items:flex-start;padding:14px 0;border-bottom:1px solid var(--line);
text-decoration:none;color:inherit}
.haber:last-child{border-bottom:0}
.haber .metin{flex:1;min-width:0}
.haber h3{font-size:16.5px;font-weight:600;line-height:1.32;letter-spacing:-.01em;margin-bottom:5px}
.haber .alt{font-size:12px;color:var(--muted)}
.haber img{width:88px;height:88px;border-radius:8px;object-fit:cover;flex:0 0 88px;background:#f2f2f7}
.reklam{margin:16px 0;padding:16px;border:1px solid var(--line);border-radius:10px;background:#fafafa}
.reklam .r{font-size:9px;letter-spacing:.16em;text-transform:uppercase;color:#a1a1a6;margin-bottom:6px}
.reklam p{font-size:13.5px;color:#3a3a3c}
footer{margin-top:40px;padding-top:20px;border-top:1px solid var(--line);color:var(--muted);font-size:12.5px}
footer a{color:var(--accent);text-decoration:none}
@media (max-width:420px){.haber img{width:76px;height:76px;flex-basis:76px}}
"""


def _img(url, sinif="", alt=""):
    if not url:
        return ""
    return (f'<img class="{sinif}" src="{html.escape(url, quote=True)}" alt="{html.escape(alt, quote=True)}"'
            ' loading="lazy" decoding="async" onerror="this.style.display=\'none\'">')


def sayfa(paket, ulke):
    d = datetime.fromisoformat(paket["gun"])
    bolumler = paket["bolumler"]
    manset = bolumler[0] if bolumler else None
    gruplar = {}
    for b in bolumler:
        gruplar.setdefault(b["bolum"], []).append(b)

    parca = [f"""<!DOCTYPE html><html lang="{ulke['dil']}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Papix News — {d.day} {AYLAR[d.month - 1]} bülteni</title>
<meta name="description" content="{len(bolumler)} haber: Türkiye, dünya, ekonomi, spor, magazin, yapay zekâ.">
<meta property="og:title" content="Papix News — {d.day} {AYLAR[d.month - 1]} bülteni">
<meta property="og:type" content="article">
<meta property="og:url" content="{ulke['domain']}/bulten/{paket['gun']}/">
{f'<meta property="og:image" content="{html.escape(manset["gorsel"], quote=True)}">' if manset and manset.get("gorsel") else ''}
<link rel="canonical" href="{ulke['domain']}/bulten/{paket['gun']}/">
<style>{CSS}</style></head><body>
<header><div class="bar"><a class="brand" href="{ulke['domain']}/"><span class="dot"></span>Papix <b>News</b></a>
<span class="tarih">{GUNLER[d.weekday()]}, {d.day} {AYLAR[d.month - 1]}</span></div></header>
<div class="wrap">"""]

    if manset:
        parca.append(f"""<div class="ust"><div class="etiket">Manşet</div>
<h1><a href="{html.escape(manset['link'], quote=True)}">{html.escape(manset['baslik'])}</a></h1>
<p>{html.escape(manset.get('ozet') or '')}</p>
<span class="kaynak">{html.escape(manset['kaynak'])}</span>
{_img(manset.get('gorsel', ''), 'gorsel', manset['baslik'])}</div>""")

    for bolum, items in gruplar.items():
        if bolum == "MANŞET":
            continue
        parca.append(f'<h2>{html.escape(bolum)}</h2><div class="liste">')
        for j, b in enumerate(items, 1):
            parca.append(f"""<a class="haber" href="{html.escape(b['link'], quote=True)}">
<div class="metin"><h3>{html.escape(b['baslik'])}</h3>
<span class="alt">{html.escape(b['kaynak'])}</span></div>
{_img(b.get('gorsel', ''), '', b['baslik'])}</a>""")
            if j == 5:
                parca.append("""<div class="reklam"><div class="r">Reklam</div>
<p>Burada markanız olabilir. Papix News her sabah on binlerce kişiye ulaşır.</p></div>""")
        parca.append("</div>")

    parca.append(f"""<footer>Papix News · her sabah 08:00 · <a href="{ulke['domain']}/">papixnews</a><br>
Haberler kaynağından alıntıdır; telif hakları ilgili yayıncıya aittir.</footer>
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
