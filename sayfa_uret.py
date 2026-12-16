#!/usr/bin/env python3
"""Her ulke icin ayri sayfa uretir: site/<kod>/index.html

Kullanim: python3 sayfa_uret.py
Girdi   : ulkeler.json
Cikti   : site/index.html + site/<kod>/index.html
"""
import json
from pathlib import Path

PAGE = """<!DOCTYPE html>
<html lang="{{LANG}}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{TITLE}}</title>
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-7811678155462430" crossorigin="anonymous"></script>
<meta name="description" content="{{ALT}}">
<link rel="canonical" href="{{CANONICAL}}">
<meta property="og:type" content="website">
<meta property="og:title" content="{{TITLE}}">
<meta property="og:description" content="{{ALT}}">
<meta property="og:url" content="{{CANONICAL}}">
{{HREFLANG}}
<style>
*{box-sizing:border-box;margin:0;padding:0}
:root{--paper:#F7F4EC;--ink:#14110E;--muted:#6B6357;--accent:#E0431F;--line:rgba(20,17,14,.16)}
html{-webkit-text-size-adjust:100%}
body{background:var(--paper);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;line-height:1.5;
background-image:radial-gradient(circle at 85% 0%,rgba(224,67,31,.07),transparent 45%),linear-gradient(var(--line) 1px,transparent 1px);background-size:auto,100% 96px}
.wrap{max-width:760px;margin:0 auto;padding:0 24px}
header{border-bottom:1px solid var(--line)}
.bar{display:flex;align-items:center;justify-content:space-between;height:64px}
.brand{display:flex;align-items:center;gap:9px;font-weight:700;letter-spacing:-.02em;font-size:15px}
.brand b{color:var(--accent);font-weight:700}
.dot{width:9px;height:9px;border-radius:50%;background:var(--accent);box-shadow:0 0 0 4px rgba(224,67,31,.14)}
.lang{display:flex;gap:2px;font-size:12px;letter-spacing:.08em}
.lang a{color:var(--muted);text-decoration:none;padding:6px 8px;border:1px solid transparent;border-radius:2px}
.lang a:hover{color:var(--ink)}
.lang a.on{border-color:var(--line);color:var(--ink);background:#fff}
main{padding:64px 0 40px}
.eyebrow{display:flex;align-items:center;gap:10px;font-size:11px;letter-spacing:.2em;text-transform:uppercase;color:var(--accent);margin-bottom:26px}
.eyebrow::before{content:"";width:30px;height:1px;background:currentColor}
h1{font-family:Georgia,"Times New Roman",serif;font-weight:400;font-size:clamp(36px,7vw,68px);line-height:.97;letter-spacing:-.035em;text-wrap:balance}
h1 b{font-weight:400;color:var(--accent);font-style:italic}
p.alt{color:var(--muted);font-size:16.5px;max-width:48ch;margin:24px 0 32px}
.cta{display:inline-flex;align-items:center;gap:12px;background:var(--ink);color:var(--paper);text-decoration:none;
padding:16px 24px;font-size:15px;font-weight:600;letter-spacing:.01em;border-radius:3px;transition:.2s}
.cta:hover{background:var(--accent);gap:18px}
.cta svg{transition:.2s}
.clock{display:flex;align-items:center;gap:8px;margin-top:18px;font-size:12.5px;color:var(--muted);letter-spacing:.04em}
.clock b{color:var(--ink);font-variant-numeric:tabular-nums}
.list{margin:56px 0 0;border-top:1px solid var(--line)}
.item{display:grid;grid-template-columns:44px 1fr;gap:16px;padding:18px 0;border-bottom:1px solid var(--line);align-items:baseline}
.item span{font-family:Georgia,serif;font-size:13px;color:var(--muted)}
.item p{font-family:Georgia,serif;font-size:clamp(18px,2.6vw,23px);letter-spacing:-.02em;line-height:1.25}
.bullets{display:grid;gap:10px;margin:34px 0 0;padding:0;list-style:none}
.bullets li{display:flex;gap:10px;font-size:14.5px;color:#3A342C}
.bullets li::before{content:"—";color:var(--accent)}
footer.wrap{margin-top:0;padding:22px 0 46px;font-size:12.5px;color:var(--muted);display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}
@media (max-width:520px){main{padding-top:44px}.item{grid-template-columns:32px 1fr}}
</style>
</head>
<body>
<header><div class="wrap bar">
  <div class="brand"><span class="dot"></span>Papix <b>News</b> · {{BAYRAK}}</div>
  <nav class="lang">{{SWITCH}}</nav>
</div></header>
<main class="wrap">
  <div class="eyebrow">{{ODAK}} · {{SAAT}}</div>
  <h1>{{H1}}</h1>
  <p class="alt">{{ALT}}</p>
  <a class="cta" href="https://t.me/{{KANAL}}" target="_blank" rel="noopener">
    {{CTA}}
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M5 12h14M13 6l6 6-6 6"/></svg>
  </a>
  <div class="clock">{{NEXT}} <b id="cd">--:--:--</b></div>
  <ul class="bullets">{{MADDELER}}</ul>
  <div class="list">{{ORNEK}}</div>
</main>
<footer class="wrap">
  <span>{{NOT}}<br><a href="https://naberlo627-cyber.github.io/hakkinda.html">Hakkında</a> · <a href="https://naberlo627-cyber.github.io/gizlilik.html">Gizlilik</a> · <a href="https://naberlo627-cyber.github.io/iletisim.html">İletişim</a></span>
  <span>Kaynaklar: {{KAYNAKLAR}}</span>
  <span>Papix News</span>
</footer>
<script>
(function(){
  var h=8,m=0;
  function tick(){
    var n=new Date(),t=new Date(n.getFullYear(),n.getMonth(),n.getDate(),h,m,0,0);
    if(t<=n)t.setDate(t.getDate()+1);
    var s=Math.floor((t-n)/1000);
    var hh=String(Math.floor(s/3600)).padStart(2,"0");
    var mm=String(Math.floor(s%3600/60)).padStart(2,"0");
    var ss=String(s%60).padStart(2,"0");
    document.getElementById("cd").textContent=hh+":"+mm+":"+ss;
  }
  tick();setInterval(tick,1000);
})();
</script>
</body>
</html>"""

NEXT = {
    "tr": "Sonraki bülten:",
    "de": "Nächste Ausgabe:",
    "nl": "Volgende editie:",
}
TITLE = {
    "tr": "Papix News — her sabah 08:00'de 10 haber",
    "de": "Papix News — jeden Morgen um 08:00 die 5 wichtigsten KI-News",
    "nl": "Papix News — elke ochtend om 08:00 de 5 belangrijkste AI-nieuwtjes",
}


def kaynak_ozeti(c):
    adlar = []
    for kat in c.get("kategoriler", []):
        for k in kat["kaynaklar"]:
            if k["ad"] not in adlar:
                adlar.append(k["ad"])
    for k in c.get("kaynaklar", []):
        if k["ad"] not in adlar:
            adlar.append(k["ad"])
    return ", ".join(adlar[:4]) + ("…" if len(adlar) > 4 else "")


def switch(cur, items):
    out = []
    for c in items:
        cls = ' class="on"' if c["kod"] == cur["kod"] else ""
        out.append(f'<a href="{c["domain"]}/{c["kod"]}/"{cls}>{c["bayrak"]}</a>')
    return "".join(out)


def hreflang(items):
    out = [f'<link rel="alternate" hreflang="{c["dil"]}" href="{c["domain"]}/{c["kod"]}/">' for c in items]
    out.append(f'<link rel="alternate" hreflang="x-default" href="{items[0]["domain"]}/{items[0]["kod"]}/">')
    return "\n".join(out)


def render(cur, items):
    maddeler = "".join(f"<li>{x}</li>" for x in cur["maddeler"])
    ornek = "".join(
        f'<div class="item"><span>{i:02d}</span><p>{x}</p></div>'
        for i, x in enumerate(cur["ornek"], 1)
    )
    html = PAGE
    for k, v in {
        "{{LANG}}": cur["dil"],
        "{{TITLE}}": TITLE[cur["dil"]],
        "{{H1}}": cur["h1"],
        "{{ALT}}": cur["alt"],
        "{{CTA}}": cur["cta"],
        "{{KANAL}}": cur["kanal"].lstrip("@"),
        "{{SAAT}}": cur["saat"],
        "{{ULKE}}": cur["ulke"],
        "{{ODAK}}": cur["odak"],
        "{{BAYRAK}}": cur["bayrak"],
        "{{NOT}}": cur["not"],
        "{{NEXT}}": NEXT[cur["dil"]],
        "{{MADDELER}}": maddeler,
        "{{ORNEK}}": ornek,
        "{{SWITCH}}": switch(cur, items),
        "{{CANONICAL}}": cur["domain"] + "/" + cur["kod"] + "/",
        "{{HREFLANG}}": hreflang(items),
        "{{KAYNAKLAR}}": kaynak_ozeti(cur),
    }.items():
        html = html.replace(k, v)
    return html


def main():
    items = json.loads(Path("ulkeler.json").read_text(encoding="utf-8"))
    site = Path("site")
    for c in items:
        d = site / c["kod"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(render(c, items), encoding="utf-8")
        print(f"yazildi: {d/'index.html'}")

    links = "".join(
        f'<a class="row" href="{c["kod"]}/index.html"><b>{c["bayrak"]}</b><span>{c["ulke"]}</span><i>→</i></a>'
        for c in items
    )
    (site / "index.html").write_text(f"""<!DOCTYPE html>
<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Papix News — ülke seç</title>
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-7811678155462430" crossorigin="anonymous"></script>
<style>
*{{box-sizing:border-box;margin:0}}
body{{background:#F7F4EC;color:#14110E;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;min-height:100vh;display:grid;place-items:center;padding:24px}}
.box{{width:100%;max-width:460px}}
h1{{font-family:Georgia,serif;font-weight:400;font-size:34px;letter-spacing:-.03em;margin-bottom:6px}}
p{{color:#6B6357;font-size:14px;margin-bottom:28px}}
.row{{display:flex;align-items:center;gap:14px;padding:18px 16px;border:1px solid rgba(20,17,14,.16);background:#fff;text-decoration:none;color:inherit;margin-bottom:8px}}
.row:hover{{border-color:#14110E}}
.row b{{font-size:12px;letter-spacing:.12em;color:#E0431F;width:26px}}
.row span{{font-size:16px}}
.row i{{margin-left:auto;font-style:normal;color:#6B6357}}
</style></head><body><div class="box">
<h1>Papix <b style="color:#E0431F">News</b></h1><p>Ülke seç / Land wählen / Kies land</p>{links}
</div></body></html>""", encoding="utf-8")
    print("yazildi: site/index.html")


if __name__ == "__main__":
    main()
