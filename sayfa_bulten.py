#!/usr/bin/env python3
"""Gunluk bulten sayfasi: bolumler katlanir, haberler kendi sitemizde."""
import html
import json
import re
import sys

import alinti as alinti_mod
import gorsel as gorsel_mod
from datetime import date, datetime
from pathlib import Path

ULKELER = {c["kod"]: c for c in json.loads(Path("ulkeler.json").read_text(encoding="utf-8"))}
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
         "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]

KOK = "https://naberlo627-cyber.github.io"
CSS_SURUM = "15"

ADSENSE = ('<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js'
           '?client=ca-pub-7811678155462430" crossorigin="anonymous"></script>')

CSS = """@font-face{font-family:"Inter";font-style:normal;font-weight:400 600;font-display:swap;src:url("fonts/inter-normal-latin-ext.woff2") format("woff2");unicode-range:U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+0304, U+0308, U+0329, U+1D00-1DBF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C4, U+2113, U+2C60-2C7F, U+A720-A7FF}
@font-face{font-family:"Inter";font-style:normal;font-weight:400 600;font-display:swap;src:url("fonts/inter-normal-latin.woff2") format("woff2");unicode-range:U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD}
@font-face{font-family:"Playfair Display";font-style:italic;font-weight:400 700;font-display:swap;src:url("fonts/playfair-italic-latin-ext.woff2") format("woff2");unicode-range:U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+0304, U+0308, U+0329, U+1D00-1DBF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C4, U+2113, U+2C60-2C7F, U+A720-A7FF}
@font-face{font-family:"Playfair Display";font-style:italic;font-weight:400 700;font-display:swap;src:url("fonts/playfair-italic-latin.woff2") format("woff2");unicode-range:U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD}
@font-face{font-family:"Playfair Display";font-style:normal;font-weight:400 700;font-display:swap;src:url("fonts/playfair-normal-latin-ext.woff2") format("woff2");unicode-range:U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+0304, U+0308, U+0329, U+1D00-1DBF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C4, U+2113, U+2C60-2C7F, U+A720-A7FF}
@font-face{font-family:"Playfair Display";font-style:normal;font-weight:400 700;font-display:swap;src:url("fonts/playfair-normal-latin.woff2") format("woff2");unicode-range:U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD}
*{box-sizing:border-box;margin:0;padding:0}
:root{--bg:#fff;--ink:#111;--muted:#6e6e73;--accent:#E0431F;--line:#e8e8ed;--soft:#fafafa;--serif:"Playfair Display",Georgia,"Times New Roman",serif;--sans:"Inter",-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
body{background:var(--bg);color:var(--ink);line-height:1.45;-webkit-font-smoothing:antialiased;
font-family:var(--sans);font-size:16px;letter-spacing:-.005em}
.wrap{max-width:680px;margin:0 auto;padding:0 20px 56px}
.wrap.bolumlu{max-width:1040px}
aside{display:none}
header{position:sticky;top:0;background:rgba(255,255,255,.96);backdrop-filter:saturate(180%) blur(14px);z-index:20}
.bar{display:flex;align-items:center;gap:14px;height:52px;max-width:1040px;margin:0 auto;padding:0 20px}
.brand{display:inline-flex;align-items:center;text-decoration:none}
.logo{height:28px;width:auto;display:block}
.foto-kaynak{font-size:11px;line-height:1.4;color:var(--muted);margin:-4px 0 16px}
.dilimler-alt{max-width:1040px;margin:44px auto 0;padding:0 20px;border-top:1px solid var(--line);
display:flex;flex-wrap:wrap;align-items:center;gap:26px}
.dilimler-alt > span{font-size:10.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--muted);
margin-right:auto;padding:15px 0}
.dilim{display:inline-flex;align-items:center;min-height:44px;padding:0 2px;font-size:14px;
text-decoration:none;color:var(--muted);letter-spacing:.02em;font-variant-numeric:tabular-nums;
transition:color .15s ease}
.dilim:hover{color:var(--ink)}
.dilim.on{color:var(--ink);font-weight:600;box-shadow:inset 0 -2px 0 var(--ink)}
.dilim.yok{color:rgba(20,17,14,.28);cursor:default}
@media(max-width:520px){.dilimler-alt{gap:18px}.dilimler-alt > span{flex:1 1 100%;padding:15px 0 0}
.dilim{padding-bottom:2px}}
.dot{width:7px;height:7px;border-radius:50%;background:var(--accent)}
.tarih{font-size:12px;color:var(--muted)}
.bar{position:relative}
.sec-pick{margin-left:0;display:inline-flex;align-items:center;gap:8px;background:none;border:0;
font:inherit;font-size:13.5px;color:var(--muted);cursor:pointer;padding:6px 2px;transition:color .15s ease}
.sec-pick:hover,.sec-pick b{color:var(--ink)}
.sec-pick b{font-weight:600}
.sec-ok{width:6px;height:6px;border-right:1.5px solid currentColor;border-bottom:1.5px solid currentColor;
transform:rotate(45deg) translateY(-2px);transition:transform .2s ease}
header.acik .sec-ok{transform:rotate(-135deg) translateY(-2px)}
.sec-panel{display:none;position:absolute;right:14px;top:48px;width:248px;max-height:70vh;overflow:auto;
background:#fff;border:1px solid rgba(20,17,14,.12);border-radius:14px;
box-shadow:0 20px 44px rgba(20,17,14,.15);padding:6px;z-index:40}
header.acik .sec-panel{display:block}
.sec-panel a{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:9px 12px;
border-radius:9px;color:var(--ink);text-decoration:none;font-size:14px}
.sec-panel a:hover{background:#F7F4EC}
.sec-panel a.on{background:#F7F4EC;font-weight:600}
.ust{padding:26px 0 8px}
.etiket{font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:600;margin-bottom:8px}
h1,.ust h2{font-family:var(--serif);font-weight:600;font-size:clamp(27px,6vw,41px);line-height:1.13;
letter-spacing:-.018em;margin-bottom:12px}
h1 a,.ust h2 a{color:var(--ink);text-decoration:none}
.ust h2{display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.ust p{color:var(--muted);font-size:15.5px;margin-bottom:10px}
.kaynak{font-size:12px;color:var(--muted)}
.gorsel{width:100%;aspect-ratio:16/9;object-fit:cover;object-position:center;border-radius:10px;
margin:14px 0 20px;background:#EDE8DC;display:block}
.ust .gorsel{max-height:400px;aspect-ratio:16/9}
.bolum{display:none;margin-top:26px;scroll-margin-top:128px}
.bolum.acik{display:block}
.bolumler-alt h2{font-size:12.5px;letter-spacing:.13em;text-transform:uppercase;
color:var(--accent);font-weight:700;padding:18px 0 12px;margin:0}
.alt-baslik{font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);margin:26px 0 10px}
.aramalar{font-size:14.5px;color:var(--muted);line-height:1.9}
.alinti{margin:32px 0 6px;padding:20px 0 18px;border-top:1px solid rgba(20,17,14,.16);border-bottom:1px solid rgba(20,17,14,.16)}
.alinti blockquote{margin:0 0 16px;font-family:var(--serif);font-size:21px;line-height:1.5;letter-spacing:-.012em;color:var(--ink)}
.alinti-etiket{font-size:10px;letter-spacing:.16em;text-transform:uppercase;color:var(--accent);margin-bottom:12px}
.alinti-kisi{display:flex;align-items:center;gap:12px}
.alinti-kisi img,.alinti-kisi .harf{width:44px;height:44px;border-radius:50%;object-fit:cover;background:#EDE8DC;display:flex;align-items:center;justify-content:center;font-family:var(--serif);font-size:15px;color:#6B6357}
.alinti-kisi b{display:block;font-size:15px;line-height:1.3}
.alinti-kisi span{font-size:12.5px;color:var(--muted)}
@media(max-width:640px){.alinti blockquote{font-size:18px}}
.gundem{list-style:none;columns:2;column-gap:48px;padding:2px 0 8px}
.gundem li{display:flex;align-items:baseline;gap:14px;padding:10px 0;break-inside:avoid;
border-bottom:1px solid rgba(20,17,14,.08)}
.gundem .sira{font-size:11.5px;color:var(--muted);font-variant-numeric:tabular-nums;min-width:16px}
.gundem .ad{font-size:15px;color:var(--ink)}
@media(max-width:640px){.gundem{columns:1}}
.bolumler-alt{margin-top:30px;scroll-margin-top:112px}
.bolum .liste{padding-bottom:10px}
.liste{display:flex;flex-direction:column;gap:10px;padding:6px 0 14px}
.haber{display:flex;gap:16px;align-items:center;padding:12px 14px;text-decoration:none;color:inherit;
border-radius:14px;background:#FAF8F3;transition:background .15s ease,box-shadow .15s ease}
.haber:hover{background:#fff;box-shadow:0 2px 10px rgba(20,18,12,.07)}
.haber .metin{flex:1;min-width:0;padding-right:4px}
.haber h3{font-family:var(--serif);font-size:17.5px;font-weight:600;line-height:1.32;letter-spacing:-.01em}
.haber .alt{font-size:12px;color:var(--muted)}
.haber img{width:108px;height:96px;border-radius:10px;object-fit:cover;object-position:center;
flex:0 0 108px;background:#EDE8DC}
@media(max-width:760px){
.haber{gap:12px;padding:12px 8px}
.haber h3{font-size:15.5px}
.haber img{width:88px;height:88px;flex:0 0 88px}}
.ilgili{margin:30px 0 6px;border-top:1px solid rgba(20,17,14,.16);padding-top:16px}
.ilgili-ad{font-size:11.5px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);margin-bottom:8px}
.ilgili a{display:block;font-size:14.5px;color:var(--ink);text-decoration:none;padding:8px 0;border-bottom:1px solid rgba(20,17,14,.07)}
.ilgili a:hover{color:var(--accent)}
footer{margin-top:44px;color:var(--muted);font-size:12.5px}
footer a{color:var(--accent);text-decoration:none}
.geri{display:inline-block;margin:22px 0 0;font-size:13px;color:var(--accent);text-decoration:none}
.icerik p{font-size:16.8px;line-height:1.72;margin-bottom:17px}
.icerik p:first-of-type{margin-top:0}
.icerik p:first-of-type::first-letter{float:left;font-family:var(--serif);font-weight:500;font-size:56px;line-height:.86;padding:6px 10px 0 0}
.kacmasin{margin:34px 0 6px}
.kacmasin h2{font-size:12px;letter-spacing:.13em;text-transform:uppercase;color:var(--accent);margin-bottom:14px}
.kartlar{display:grid;gap:12px}
.kart{display:flex;height:150px;text-decoration:none;background:var(--accent);border-radius:10px;overflow:hidden;color:#fff}
.kart img{width:40%;flex:0 0 40%;height:100%;object-fit:cover;margin:0;border-radius:0;aspect-ratio:auto}
.kart .km{padding:14px 14px 14px 16px;display:flex;flex-direction:column;justify-content:center;gap:10px;min-width:0}
.kart h3{font-size:14.5px;line-height:1.3;color:#fff;font-weight:600;display:-webkit-box;
-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.kart .dugme{align-self:flex-start;background:#fff;color:var(--accent);font-size:12px;font-weight:700;padding:6px 11px;border-radius:14px}
@media(min-width:620px){.kartlar{grid-template-columns:1fr 1fr}}
.kaynaklar{margin-top:26px}
.kaynaklar h2{font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);margin-bottom:10px}
.kaynaklar a{display:block;font-size:14px;color:var(--ink);text-decoration:none;padding:10px 0}
.kaynaklar a:hover{color:var(--accent)}
aside h2{font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--muted);margin-bottom:12px}
aside a{display:flex;justify-content:space-between;gap:10px;font-size:13.5px;color:var(--ink);
text-decoration:none;padding:8px 0}
aside a:hover{color:var(--accent)}
aside a span{color:var(--muted);font-size:12px}
@media (min-width:1000px){
.reklam{background:#EFEBE0;border-radius:14px;padding:16px;margin:26px 0;display:flex;
flex-direction:column;align-items:center;justify-content:center;gap:8px;overflow:hidden}
.reklam .retiket{font-size:10px;letter-spacing:.16em;text-transform:uppercase;color:#A79E8D}
.reklam .rbos{font-size:13px;color:#A79E8D}
.reklam.ust{min-height:104px;margin-top:0}
.reklam.liste{min-height:120px}
.reklam.yan{min-height:250px;margin-top:22px}
.reklam.haber{min-height:250px}
@media(max-width:760px){.reklam.ust,.reklam.liste{min-height:90px}}
.wrap.bolumlu{display:grid;grid-template-columns:minmax(0,660px) 232px;gap:46px;align-items:start}
.wrap.bolumlu>main{min-width:0}
aside{display:block;position:sticky;top:118px}
}
@media (max-width:420px){.haber img{width:74px;height:74px;flex-basis:74px}}
"""

JS = """
function secIsaretle(id){
document.querySelectorAll('.sec-panel a').forEach(function(x){x.classList.remove('on')});
var l=document.querySelector('.sec-panel a[data-b="'+id+'"]');if(!l)return;
l.classList.add('on');
var ad=document.getElementById('secAd');if(ad)ad.textContent=l.getAttribute('data-ad');
}
function bolumAc(id){
var b=document.getElementById('b-'+id);if(!b)return;
document.querySelectorAll('.bolum').forEach(function(x){x.classList.remove('acik')});
b.classList.add('acik');secIsaretle(id);
var sb=document.querySelector('header');if(sb)sb.classList.remove('acik');
if(history.replaceState)history.replaceState(null,'','#b-'+id);
b.scrollIntoView({behavior:'smooth',block:'start'});}
function bolumGeri(){
var id=(location.hash||'').replace('#b-','');
var b=id?document.getElementById('b-'+id):null;if(!b)return false;
document.querySelectorAll('.bolum').forEach(function(x){x.classList.remove('acik')});
b.classList.add('acik');secIsaretle(id);return true;}
function secAc(e){
if(e)e.stopPropagation();
var b=document.querySelector('header');if(!b)return;
var a=b.classList.toggle('acik');
var t=document.getElementById('secBtn');if(t)t.setAttribute('aria-expanded',a?'true':'false');}
document.addEventListener('click',function(e){
var b=document.querySelector('header');if(b&&!b.contains(e.target))b.classList.remove('acik');});
document.addEventListener('keydown',function(e){
if(e.key==='Escape'){var b=document.querySelector('header');if(b)b.classList.remove('acik');}});
window.addEventListener('hashchange',function(){if(bolumGeri())window.scrollTo({top:0});});
bolumGeri();
"""


KAYNAK_DEGIS = [("kaynaklarda", "haberlerde"), ("kaynakların", "haberlerin"),
                ("kaynakları", "haberleri"), ("kaynaklar", "haberler"),
                ("kaynağı", "haberi"), ("kaynağa", "habere"), ("kaynağın", "haberin"),
                ("Kaynaklarda", "Haberlerde"), ("Kaynakların", "Haberlerin"),
                ("Kaynakları", "Haberleri"), ("Kaynaklar", "Haberler"),
                ("Kaynağı", "Haberi"), ("Kaynağa", "Habere"), ("Kaynağın", "Haberin"),
                ("Kaynak", "Haber"), ("kaynak", "haber")]


def _yayin_adlari():
    adlar = {"Hürriyet", "Sözcü", "NTV", "Sabah", "Cumhuriyet", "BirGün", "Yeni Şafak",
             "Habertürk", "TRT Haber", "Anadolu Ajansı", "BBC Türkçe", "Deutsche Welle",
             "DW Türkçe", "Reuters", "Bloomberg", "The Guardian", "DHA", "İHA", "Takvim",
             "Akşam", "Yeniçağ", "Evrensel", "Korkusuz", "A Haber", "Star", "Milat",
             "Güneş", "Yeni Akit", "Halk TV", "Tele1", "Gazete Duvar", "T24", "Medyascope",
             "Bild", "Spiegel", "FAZ", "Süddeutsche", "Zeit", "Welt", "Tagesschau",
             "NOS", "NRC", "Volkskrant", "Telegraaf", "AD.nl", "RTL Nieuws"}
    try:
        for u in json.loads(Path("ulkeler.json").read_text(encoding="utf-8")):
            for k in u.get("kategoriler", []):
                for kyn in k.get("kaynaklar", []):
                    ad = (kyn.get("ad") or "").strip()
                    if ad:
                        adlar.add(ad)
    except Exception:
        pass
    return sorted((a for a in adlar if len(a) > 3), key=len, reverse=True)


YAYINLAR = _yayin_adlari()


def _yayin_temizle(s):
    desen = "|".join(re.escape(a) for a in YAYINLAR)
    s = re.sub(rf"(?:{desen})(?:['’][a-zçğıöşü]+)?", "haber sitesi", s)
    s = re.sub(r"haber sitesi\s*(?:['’]?[a-zçğıöşü]+)?\s*(?:haberine|haberinde|"
               r"aktardığına|bildirdiğine)\s*göre,?\s*", "Haberlerde ", s)
    s = re.sub(r"haber sitesi\s*(?:['’]?[a-zçğıöşü]+)?\s*göre,?\s*",
               "Gelen bilgilere göre ", s)
    s = re.sub(r"\bhaber sitesi\b", "haberler", s)
    s = re.sub(r"\bhaberler da\b", "Ayrıca", s)
    return s


def _ozet_temiz(s, cumle=2, azami=300):
    """Ozeti ilk cumlelerde topla; baslik yigini halinde gelirse kes."""
    s = " ".join((s or "").split())
    if not s:
        return ""
    parcalar = re.split(r"(?<=[.!?])\s+", s)
    sec, alinan, kesik = "", 0, False
    for p in parcalar[:cumle]:
        aday = (sec + " " + p).strip()
        if sec and len(aday) > azami:
            kesik = True
            break
        sec, alinan = aday, alinan + 1
    if len(sec) > azami:
        sec, kesik = sec[:azami].rsplit(" ", 1)[0].rstrip(" ,;:—-"), True
    if kesik or alinan < len(parcalar):
        sec = sec.rstrip(".") + "…"
    return sec


def _t(metin):
    """Metinde 'kaynak' ve yayin adlari geçmesin."""
    s = _yayin_temizle(metin or "")
    for a, b in KAYNAK_DEGIS:
        s = re.sub(rf"(?<!\w){re.escape(a)}(?!\w)", b, s)
    return html.escape(s)


FILIGRANLI = ("aa.com.tr", "anadolu", "iha.com.tr", "dha.com.tr", "gettyimages",
              "shutterstock", "alamy", "depophotos", "imago-images", "apimages")


GORSEL_KOTU = ("dummy", "default", "placeholder", "no-image", "noimage",
               "logo", "fallback", "brand-default", "paylas-default")


def _gorsel_uygun(url):
    """Kanal logosu / yer tutucu gorselleri gosterme."""
    a = (url or "").lower()
    if not (a.startswith("http") or a.startswith("../") or a.startswith("gorseller/")):
        return False
    return not any(k in a for k in GORSEL_KOTU)


REKLAM = {"ust": "", "liste": "", "yan": "", "haber": ""}


def _reklam(konum):
    """Reklam yuvasi. REKLAM[konum] doldurulunca gercek kod basilir."""
    kod = (REKLAM.get(konum) or "").strip()
    ic = kod or '<span class="rbos">Reklam alanı</span>'
    return (f'<div class="reklam {konum}"><span class="retiket">Reklam</span>'
            f'{ic}</div>')


def _gorsel_url(b, kok=""):
    url, tip = gorsel_mod.sec(b)
    url = html.unescape(url)
    return url if tip != "konu" else f"{kok}{url}"


def _img_b(b, sinif="", kok=""):
    return _img(_gorsel_url(b, kok), sinif, b.get("baslik") or "",
                f"{kok}gorseller/{gorsel_mod.konu(b)}.svg")


def _img_kaynak(b):
    _, tip = gorsel_mod.sec(b)
    if tip != "varlik":
        return ""
    return '<p class="foto-kaynak">Fotoğraf: Wikimedia Commons</p>'


def _img(url, sinif="", alt="", yedek=""):
    if not _gorsel_uygun(url):
        return ""
    hata = (f"this.onerror=null;this.src='{yedek}'" if yedek
            else "this.style.display='none'")
    return (f'<img class="{sinif}" src="{html.escape(url, quote=True)}" alt="{html.escape(alt, quote=True)}"'
            f' loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="{hata}">')


def _baslik(s):
    def k(w):
        w = w.replace("İ", "i").replace("I", "ı")
        return w[:1].upper() + w[1:].lower() if w else w
    return " ".join(k(w) for w in s.split(" "))


_TR_HARF = str.maketrans({"i": "İ", "ı": "I"})


def _trend_ad(t):
    ad = " ".join(w[:1].translate(_TR_HARF).upper() + w[1:] for w in t.split(" "))
    return ad.replace(" - ", " – ")


def _kimlik(ad):
    return re.sub(r"[^a-z0-9]+", "-", ad.lower()).strip("-")


def _dilimler(paket, ulke):
    """Gunun dort dilimi; yayinlanmamis olan tiklanamaz."""
    cipler = []
    for d, etiket in (("08", "08:00"), ("12", "12:00"), ("19", "19:00"), ("24", "24:00")):
        var = Path(f"site/bulten/{paket['gun']}-{d}").exists()
        if paket.get("dilim") == d:
            cipler.append(f'<span class="dilim on">{etiket}</span>')
        elif var:
            cipler.append(f'<a class="dilim" href="../../bulten/{paket["gun"]}-{d}/">'
                          f'{etiket}</a>')
        else:
            cipler.append(f'<span class="dilim yok" title="Henüz yayınlanmadı">{etiket}</span>')
    return "".join(cipler)


def sayfa(paket, ulke):
    d = datetime.fromisoformat(paket["gun"])
    yol = paket.get("yol") or paket["gun"]
    dilim = paket.get("dilim") or ""
    saat = f" — {dilim}:00 bülteni" if dilim else ""
    kok = "../../"
    bolumler = paket["bolumler"]
    manset = bolumler[0] if bolumler else None
    gruplar = {}
    for b in bolumler:
        gruplar.setdefault(b["bolum"], []).append(b)
    bolum_adlari = [b for b in gruplar if b != "MANŞET"]

    ilk = bolum_adlari[0]
    nav = ['<button class="sec-pick" id="secBtn" aria-expanded="false" onclick="secAc(event)">'
           f'<b id="secAd">{html.escape(_baslik(ilk))}</b>'
           '<span class="sec-ok" aria-hidden="true"></span></button>',
           '<div class="sec-panel">']
    for i, bolum in enumerate(bolum_adlari):
        k = _kimlik(bolum)
        sinif = ' class="on"' if i == 0 else ""
        ad = html.escape(_baslik(bolum), quote=True)
        nav.append(f'<a href="#b-{k}"{sinif} data-b="{k}" data-ad="{ad}" '
                   f'onclick="bolumAc(\'{k}\');return false;">'
                   f'{html.escape(_baslik(bolum))}</a>')
    nav.append("</div>")

    dilim_link = _dilimler(paket, ulke) if dilim else ""
    dilim_html = (f'<div class="dilimler-alt"><span>G\u00fcn\u00fcn b\u00fcltenleri</span>'
                  f'{dilim_link}</div>') if dilim_link.count('class="dilim') > 1 else ""

    parca = [f"""<!DOCTYPE html><html lang="{ulke['dil']}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Papix News — {d.day} {AYLAR[d.month - 1]}{saat}</title>
<meta name="description" content="{len(bolumler)} haber, {len(gruplar) - 1} alan. Her sabah 08:00.">
<meta property="og:title" content="Papix News — {d.day} {AYLAR[d.month - 1]} bülteni">
<meta property="og:type" content="article">
<meta property="og:url" content="{ulke['domain']}/bulten/{yol}/">
{f'<meta property="og:image" content="{html.escape(manset["gorsel"] if gorsel_mod.sec(manset)[1] != "konu" else ulke["domain"] + "/" + gorsel_mod.sec(manset)[0], quote=True)}">' if manset else ''}
<link rel="canonical" href="{ulke['domain']}/bulten/{yol}/">
<link rel="icon" href="{kok}favicon.png"><link rel="stylesheet" href="{kok}style.css?v={CSS_SURUM}">{ADSENSE}</head><body>
<header><div class="bar"><a class="brand" href="{kok}bulten/{yol}/"><img class="logo" src="{kok}logo.png" srcset="{kok}logo.png 1x, {kok}logo@2x.png 2x" alt="Papix News" height="28"></a>{''.join(nav)}</div></header>
<div class="wrap bolumlu"><main>
{_reklam("ust")}
"""]

    for i, bolum in enumerate(bolum_adlari):
        items = list(gruplar[bolum])
        kim = _kimlik(bolum)
        acik = " acik" if i == 0 else ""
        if i == 0 and manset and manset.get("bolum") not in bolum_adlari:
            one, etiket = manset, "Manşet"
        else:
            one, etiket = (items.pop(0) if items else None), _baslik(bolum)
        parca.append(f'<section class="bolum{acik}" id="b-{kim}">')
        if one:
            parca.append(f"""<div class="ust"><div class="etiket">{html.escape(etiket)}</div>
<h2><a href="{kok}haber/{one['slug']}/">{html.escape(one['baslik'])}</a></h2>
<p>{_t(_ozet_temiz(one.get('ozet')))}</p>
{_img_b(one, 'gorsel', kok)}</div>""")
        kartli = []
        if len(items) >= 4:
            for b in reversed(items):
                if b.get("gorsel") and len(kartli) < 2:
                    kartli.insert(0, b)
            items = [b for b in items if b not in kartli]
        parca.append('<div class="liste">')
        for j, b in enumerate(items, 1):
            ek = len(set(b.get("kaynaklar") or [b["kaynak"]]))
            alt = html.escape(b["kaynak"])
            parca.append(f"""<a class="haber" href="{kok}haber/{b['slug']}/">
{_img_b(b, '', kok)}
<div class="metin"><h3>{html.escape(b['baslik'])}</h3></div></a>""")
        parca.append("</div>")
        if kartli:
            parca.append('<section class="kacmasin"><h2>Gözden Kaçmasın</h2><div class="kartlar">'
                         + "".join(
                             f'<a class="kart" href="{kok}haber/{b["slug"]}/">'
                             f'{_img_b(b, "", kok)}'
                             f'<div class="km"><h3>{html.escape(b["baslik"])}</h3>'
                             '<span class="dugme">Haberi görüntüle →</span></div></a>'
                             for b in kartli)
                         + "</div></section>")
        parca.append("</section>")

    parca.append(_reklam("liste"))

    trendler = paket.get("trendler") or []
    if trendler:
        parca.append('<section class="bolumler-alt" id="b-gundemdekiler">'
                     f'<h2>Gündemdekiler</h2><div class="liste">')
        latin = [t for t in trendler
                 if not re.search(r"[\u0400-\u04FF\u0600-\u06FF\u0590-\u05FF]", t)]
        satir = "".join(f'<li><span class="sira">{i}</span>'
                        f'<span class="ad">{html.escape(_trend_ad(t))}</span></li>'
                        for i, t in enumerate(latin, 1))
        parca.append(f'<ol class="gundem">{satir}</ol></section>')

    parca.append(f"""{dilim_html}<footer>Papix News · günde dört bülten<br>
Haberler kamuya açık yayınlardan derlenir; her haberde kaynak bağlantısı verilir.<br>
<a href="{KOK}/hakkinda.html">Hakkında</a> · <a href="{KOK}/gizlilik.html">Gizlilik</a> · <a href="{KOK}/iletisim.html">İletişim</a></footer>
</main>""")

    toc = "".join(f'<a href="#b-{_kimlik(b)}" onclick="bolumAc(\'{_kimlik(b)}\');return false;">'
                  f'{html.escape(_baslik(b))}<span>{len(gruplar[b])}</span></a>'
                  for b in bolum_adlari)
    parca.append(f"""<aside>{_reklam("yan")}
</aside>
</div><script>{JS}</script></body></html>""")
    return "\n".join(parca)


IKTIDAR = ("sabah", "yeni şafak", "yeni safak", "akşam", "aksam", "takvim", "trt",
           "a haber", "habertürk", "haberturk", "star", "güneş", "gunes", "yeni akit",
           "milat", "internet haber", "diriliş", "dirilis")
MUHALEFET = ("sözcü", "sozcu", "cumhuriyet", "birgün", "birgun", "evrensel", "korkusuz",
             "yeniçağ", "yenicag", "gerçek", "gercek", "tele1", "halk tv")


def _kamp(ad):
    a = (ad or "").lower()
    if any(x in a for x in IKTIDAR):
        return "i"
    if any(x in a for x in MUHALEFET):
        return "m"
    return ""


def _gorusler(b):
    """Farkli çizgideki iki yayinin ayni haberi nasil verdigini yan yana koyar."""
    ks = [k for k in (b.get("kaynak_ozetleri") or []) if k.get("ozet")]
    if len(ks) < 2:
        return ""
    secili = []
    for kampta in ("i", "m"):
        for k in ks:
            if _kamp(k["kaynak"]) == kampta and k["kaynak"] not in [x["kaynak"] for x in secili]:
                secili.append(k)
                break
    if len(secili) < 2:
        secili = ks[:2]
    parcalar = ['<h2 style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;'
                'color:var(--accent);margin:28px 0 12px">Görüşler ne dedi</h2>']
    for i, k in enumerate(secili[:2]):
        parcalar.append(f'<p{" style=\"margin-top:14px\"" if i else ""}>— {_t(k["ozet"][:320])}</p>')
    return "".join(parcalar)


def _govde(b):
    parcalar = []
    if b.get("ai_metin"):
        for p in [x.strip() for x in b["ai_metin"].split("\n") if x.strip()]:
            parcalar.append(f"<p>{_t(p)}</p>")
        return "".join(parcalar)
    ozet = _ozet_temiz(b.get("ozet"), cumle=3, azami=320)
    if ozet:
        parcalar.append(f"<p><b>{_t(ozet)}</b></p>")
    for p in b.get("paragraflar") or []:
        if p and p != ozet:
            parcalar.append(f"<p>{_t(p)}</p>")
    halk = b.get("halk") or []
    if halk:
        parcalar.append('<h2 style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;'
                        'color:var(--accent);margin:26px 0 10px">Halk ne dedi</h2>')
        if b.get("halk_ozet"):
            parcalar.append(f'<p><b>{_t(b["halk_ozet"])}</b></p>')
        for y in halk:
            parcalar.append(f'<p>— {_t(y.get("metin") or "")}</p>')
    arama = b.get("arama") or {}
    oneriler = [o for o in (arama.get("oneriler") or [])[:6] if o]
    if oneriler:
        parcalar.append('<h2 class="alt-baslik">İlgili aramalar</h2>')
        parcalar.append('<p class="aramalar">'
                        + " · ".join(html.escape(o) for o in oneriler) + "</p>")
    kaynak_ozetleri = b.get("kaynak_ozetleri") or []
    if len(kaynak_ozetleri) > 1:
        parcalar.append('<h2 style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;'
                        'color:var(--accent);margin:26px 0 10px">Kaynaklar ne diyor</h2>')
        for k in kaynak_ozetleri[:6]:
            if not k.get("ozet"):
                continue
            parcalar.append(f'<p>— {_t(k["ozet"])}</p>')
    if not parcalar:
        parcalar.append("<p>Bu haber için ayrıntı kaynak sayfasında.</p>")
    return "".join(parcalar)


def _makale_govde(b):
    """Govde; ikinci paragraftan sonra reklam yuvasi."""
    g = _govde(b)
    ilk = g.find("</p>")
    ikinci = g.find("</p>", ilk + 4) if ilk >= 0 else -1
    if ikinci < 0:
        return g + _reklam("haber")
    kes = ikinci + 4
    return g[:kes] + _reklam("haber") + g[kes:]


def _ilgili(b, kardesler):
    """Ayni bultendeki diger haberler; once ayni bolum."""
    if not kardesler:
        return ""
    ayni = [x for x in kardesler if x is not b and x.get("bolum") == b.get("bolum")]
    diger = [x for x in kardesler if x is not b and x.get("bolum") != b.get("bolum")]
    secim = (ayni + diger)[:5]
    if not secim:
        return ""
    satir = "".join(f'<a href="../{x["slug"]}/">{html.escape(x["baslik"])}</a>' for x in secim)
    return f'<div class="ilgili"><div class="ilgili-ad">Bu bültende</div>{satir}</div>'


def _alinti(b, dil="tr"):
    veri = b.get("alinti")
    if veri is None:
        try:
            veri = alinti_mod.bul(b, dil)
        except Exception:
            veri = None
    if not veri:
        return ""
    ad = html.escape(veri["ad"])
    rol = html.escape(veri.get("rol") or "")
    if veri.get("foto"):
        kisi = (f'<img src="{html.escape(veri["foto"], quote=True)}" alt="" '
                f'loading="lazy" decoding="async">')
    else:
        harf = "".join(k[0] for k in veri["ad"].split()[:2]).upper()
        kisi = f'<span class="harf">{html.escape(harf)}</span>'
    rol_html = f"<span>{rol}</span>" if rol else ""
    soz = veri["alinti"].rstrip()
    if soz[-1:] not in ".!?…":
        soz += "…"
    etiket = "Alıntı" if veri.get("tip") == "soz" else "Açıklama"
    return (f'<figure class="alinti"><div class="alinti-etiket">{etiket}</div>'
            f'<figcaption class="alinti-kisi">{kisi}'
            f'<div><b>{ad}</b>{rol_html}</div></figcaption>'
            f'<blockquote>{_t(soz)}</blockquote></figure>')


def haber_sayfasi(b, ulke, gun, yol=None, kardesler=None):
    kaynaklar = b.get("linkler") or [b["link"]]
    adlar = b.get("kaynaklar") or [b["kaynak"]]
    satirlar = []
    for i, (ad, link) in enumerate(zip(adlar, kaynaklar)):
        if i >= 6:
            break
        satirlar.append(f'<a href="{html.escape(link, quote=True)}" target="_blank" rel="noopener">'
                        f'{html.escape(ad)} — haberi aç</a>')
    return f"""<!DOCTYPE html><html lang="{ulke['dil']}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(b['baslik'])} — Papix News</title>
<meta name="description" content="{html.escape((b.get('ozet') or '')[:150], quote=True)}">
{f'<meta property="og:image" content="{html.escape(_gorsel_url(b, ulke["domain"] + "/"), quote=True)}">'}
<meta property="og:url" content="{ulke['domain']}/haber/{b['slug']}/">
<link rel="icon" href="../../favicon.png"><link rel="stylesheet" href="../../style.css?v={CSS_SURUM}">{ADSENSE}</head><body>
<header><div class="bar"><a class="brand" href="../../bulten/{yol or gun}/"><img class="logo" src="../../logo.png" srcset="../../logo.png 1x, ../../logo@2x.png 2x" alt="Papix News" height="28"></a>
</div></header>
<div class="wrap">
<div class="etiket">{html.escape(b.get('bolum') or '')}</div>
<h1>{html.escape(b['baslik'])}</h1>
{_img_b(b, 'gorsel', '../../')}
{_img_kaynak(b)}
<div class="icerik">{_makale_govde(b)}</div>
{_alinti(b, ulke["dil"])}
{_gorusler(b)}
{_ilgili(b, kardesler)}
<a class="geri" href="../../bulten/{yol or gun}/">← Günün bülteni</a>
</div></body></html>"""


def stil_yaz():
    hedef = Path("site/style.css")
    hedef.parent.mkdir(parents=True, exist_ok=True)
    if not hedef.exists() or hedef.read_text(encoding="utf-8") != CSS:
        hedef.write_text(CSS, encoding="utf-8")
    return hedef


def yaz(ulke_kod, gun=None, dilim=None):
    gun = gun or date.today().isoformat()
    ulke = ULKELER[ulke_kod]
    ad = f"out/bolumler-{gun}-{dilim}-{ulke_kod}.json" if dilim else f"out/bolumler-{gun}-{ulke_kod}.json"
    kaynak = Path(ad)
    if not kaynak.exists():
        return None
    paket = json.loads(kaynak.read_text(encoding="utf-8"))
    paket["gun"] = gun
    paket["dilim"] = dilim or ""
    paket["yol"] = f"{gun}-{dilim}" if dilim else gun
    gorsel_mod.yaz()
    hedef = Path(f"site/bulten/{paket['yol']}")
    hedef.mkdir(parents=True, exist_ok=True)
    stil_yaz()
    icerik = sayfa(paket, ulke)
    (hedef / f"{ulke_kod}.html").write_text(icerik, encoding="utf-8")
    if ulke_kod == "tr":
        (hedef / "index.html").write_text(icerik, encoding="utf-8")
    for b in paket["bolumler"]:
        hd = Path(f"site/haber/{b['slug']}")
        hd.mkdir(parents=True, exist_ok=True)
        (hd / "index.html").write_text(haber_sayfasi(b, ulke, gun, paket["yol"], paket["bolumler"]),
                                       encoding="utf-8")
    if dilim:
        _gun_yonlendir(gun, ulke)
    anasayfa(ulke_kod, gun)
    sitemap()
    return hedef


GUN_ADI = ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")


def _gun_paketleri(ulke_kod, gun):
    """Gunun uretilmis dilimleri: [(dilim, paket)]."""
    bulunan = []
    for d in ("08", "12", "19", "24"):
        yol = Path(f"out/bolumler-{gun}-{d}-{ulke_kod}.json")
        if yol.exists():
            bulunan.append((d, json.loads(yol.read_text(encoding="utf-8"))))
    return bulunan


def _son_gun(ulke_kod):
    """Uretilmis en son gun."""
    gunler = set()
    for yol in Path("out").glob(f"bolumler-*-{ulke_kod}.json"):
        m = re.match(rf"bolumler-(\d{{4}}-\d{{2}}-\d{{2}})(?:-\d{{2}})?-{ulke_kod}\.json", yol.name)
        if m:
            gunler.add(m.group(1))
    return max(gunler) if gunler else None


def anasayfa(ulke_kod, gun=None):
    """Gunun bultenlerini tek sayfada toplayan ulke ana sayfasi."""
    ulke = ULKELER[ulke_kod]
    gun = gun or _son_gun(ulke_kod)
    if not gun:
        return None
    paketler = _gun_paketleri(ulke_kod, gun)
    if not paketler:
        return None
    dilim, son = paketler[-1]
    d = date.fromisoformat(gun)
    tarih = f"{d.day} {AYLAR[d.month - 1]} {d.year}, {GUN_ADI[d.weekday()]}"

    manset = son["bolumler"][0]
    digerleri, gorulen = [], {manset["slug"]}
    for _, paket in reversed(paketler):
        for b in paket["bolumler"]:
            if b["slug"] in gorulen:
                continue
            gorulen.add(b["slug"])
            digerleri.append(b)
    kova = {}
    for b in digerleri:
        kova.setdefault(b.get("bolum") or "", []).append(b)
    digerleri = []
    while len(digerleri) < 9 and any(kova.values()):
        for b in list(kova.values()):
            if b and len(digerleri) < 9:
                digerleri.append(b.pop(0))

    satirlar = "".join(
        f'<a class="haber" href="../haber/{b["slug"]}/">{_img_b(b, "", "../")}'
        f'<div class="metin"><h3>{html.escape(b["baslik"])}</h3>'
        f'<span class="alt">{html.escape(_baslik(b.get("bolum") or ""))}</span></div></a>'
        for b in digerleri)

    saatler = "".join(
        f'<a class="dilim{" on" if x == dilim else ""}" href="../bulten/{gun}-{x}/'
        f'{"index.html" if ulke_kod == "tr" else ulke_kod + ".html"}">{x}:00</a>'
        for x, _ in paketler)

    arsiv = []
    for gun_yolu in sorted({p.name[:10] for p in Path("site/bulten").glob("2*-*")
                            if (p / f"{ulke_kod}.html").exists() or
                            (ulke_kod == "tr" and (p / "index.html").exists())}, reverse=True)[:8]:
        ad = date.fromisoformat(gun_yolu)
        arsiv.append(f'<a href="../bulten/{gun_yolu}/'
                     f'{"index.html" if ulke_kod == "tr" else ulke_kod + ".html"}">'
                     f'{ad.day} {AYLAR[ad.month - 1]} {ad.year}</a>')
    arsiv_html = (f'<div class="bolumler-alt"><h2>Arşiv</h2><div class="ilgili">'
                  f'{"".join(arsiv)}</div></div>') if arsiv else ""

    icerik = f"""<!DOCTYPE html><html lang="{ulke['dil']}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Papix News — {tarih}</title>
<meta name="description" content="{html.escape(_ozet_temiz(manset.get('ozet'))[:150], quote=True)}">
<meta property="og:title" content="Papix News — {tarih}">
<meta property="og:type" content="website">
<meta property="og:url" content="{ulke['domain']}/{ulke_kod}/">
<meta property="og:image" content="{html.escape(_gorsel_url(manset, ulke['domain'] + '/'), quote=True)}">
<link rel="canonical" href="{ulke['domain']}/{ulke_kod}/">
<link rel="icon" href="../favicon.png"><link rel="stylesheet" href="../style.css?v={CSS_SURUM}">{ADSENSE}</head><body>
<header><div class="bar"><a class="brand" href="../{ulke_kod}/"><img class="logo" src="../logo.png" srcset="../logo.png 1x, ../logo@2x.png 2x" alt="Papix News" height="28"></a>
<span class="tarih">{tarih}</span></div></header>
<div class="wrap">
<div class="ust"><div class="etiket">Günün manşeti · {dilim}:00</div>
<h1><a href="../haber/{manset['slug']}/">{html.escape(manset['baslik'])}</a></h1>
<p>{_t(_ozet_temiz(manset.get('ozet')))}</p>
{_img_b(manset, 'gorsel', '../')}</div>
<div class="bolumler-alt"><h2>Bugünün bülteni</h2><div class="liste">{satirlar}</div></div>
<div class="dilimler-alt"><span>Bülten saatleri</span>{saatler}</div>
{arsiv_html}
<footer>Papix News · günde dört bülten<br>
Haberler kamuya açık yayınlardan derlenir; her haberde kaynak bağlantısı verilir.<br>
<a href="../hakkinda.html">Hakkında</a> · <a href="../gizlilik.html">Gizlilik</a> · <a href="../iletisim.html">İletişim</a></footer>
</div></body></html>"""
    hedef = Path(f"site/{ulke_kod}/index.html")
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_text(icerik, encoding="utf-8")
    return hedef


def sitemap():
    """site/ altindaki butun sayfalardan sitemap.xml uretir."""
    kayit = {}
    for p in Path("site").rglob("*.html"):
        rel = p.relative_to("site").as_posix()
        if rel.startswith(("bulten/", "haber/")):
            kod = "tr" if p.name == "index.html" else p.stem
        elif rel.split("/")[0] in ULKELER:
            kod = rel.split("/")[0]
        else:
            kod = "tr"
        ulke = ULKELER.get(kod) or ULKELER["tr"]
        yol = rel[: -len("index.html")] if rel.endswith("index.html") else rel
        kayit[f"{ulke['domain']}/{yol}"] = p.stat().st_mtime
    satirlar = "".join(
        f"<url><loc>{html.escape(u)}</loc>"
        f"<lastmod>{datetime.fromtimestamp(t).strftime('%Y-%m-%d')}</lastmod></url>"
        for u, t in sorted(kayit.items()))
    Path("site/sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"{satirlar}</urlset>\n", encoding="utf-8")


def _gun_yonlendir(gun, ulke):
    """Gunun son dilimine yonlendiren sayfa."""
    for d in ("24", "19", "12", "08"):
        if Path(f"site/bulten/{gun}-{d}").exists():
            hedef = Path(f"site/bulten/{gun}")
            hedef.mkdir(parents=True, exist_ok=True)
            html_metin = (f'<!DOCTYPE html><meta charset="utf-8">'
                          f'<meta http-equiv="refresh" content="0;url=../{gun}-{d}/">'
                          f'<link rel="canonical" href="{ulke["domain"]}/bulten/{gun}-{d}/">')
            (hedef / f"{ulke['kod']}.html").write_text(html_metin, encoding="utf-8")
            if ulke["kod"] == "tr":
                (hedef / "index.html").write_text(html_metin, encoding="utf-8")
            return


def main():
    ulke_kod = sys.argv[1] if len(sys.argv) > 1 else "tr"
    gun = sys.argv[2] if len(sys.argv) > 2 else date.today().isoformat()
    hedef = yaz(ulke_kod, gun)
    if not hedef:
        sys.exit("Paket yok")
    print(f"yazildi: {hedef}")


if __name__ == "__main__":
    main()
