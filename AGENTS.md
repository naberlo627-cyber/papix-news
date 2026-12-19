# Papix News — proje notları

Otonom haber bülteni. 3 ülke (TR/DE/NL), günde 4 bülten, GitHub Actions üzerinde sıfır maliyet.

## Akış

```
topla.py    → RSS tara, filtrele, kümele, puanla
icerik.py   → bölüm paketi, AI döngüsü, kota freni
ai.py       → Gemini → Groq → kaynak özeti (sağlayıcı zinciri)
sayfa_bulten.py → HTML üret
sistem.py   → CLI: --bir-kez | --yayinla --dilim 08|12|19|24
```

Dilimler (UTC): 00-08 → `08`, 08-12 → `12`, 12-19 → `19`, 19-24 → `24`.

## Elle yapılan kurulum (15 Aralık 2026)

Bunlar otomatik değil, tek seferlik. Repo yeniden kurulursa tekrarlanmalı.

1. Repo oluşturuldu: `naberlo627-cyber/papix-news` (public — Pages için şart).
2. Secret eklendi: `GROQ_API_KEYS` (virgülle 2 anahtar, API ile şifrelenerek yazıldı).
3. GitHub Pages açıldı: `build_type=workflow`, adres `https://naberlo627-cyber.github.io/papix-news/`.
4. Workflow'a `yayinla_site` işi eklendi (upload-pages-artifact + deploy-pages, `site/` klasörü).

Not: Pages API'si kaynak olarak sadece `/` veya `/docs` kabul ediyor; bu yüzden
Actions ile yayın (`build_type=workflow`) seçildi, `site/` klasörü olduğu gibi kalıyor.

## Eksik secret'lar

Workflow bunları okuyor, tanımlı değilse ilgili özellik sessizce atlanıyor.

| Secret | Durum | Etkisi |
|---|---|---|
| `GROQ_API_KEYS` | ✅ var | AI metni (200 istek/gün) |
| `GEMINI_API_KEY` | ❌ yok | AI kapsama %44 → %100 olur (1.500 istek/gün) |
| `TELEGRAM_BOT_TOKEN` | ❌ yok | Telegram gönderimi çalışmaz |
| `TELEGRAM_CHAT_ID_TR/DE/NL` | ❌ yok | Kanal eşleşmesi yok |
| `REDDIT_CLIENT_ID/SECRET` | ❌ yok | Duygu analizi (opsiyonel) |
| `YOUTUBE_API_KEY` | ❌ yok | Video trendleri (opsiyonel) |

## Otomasyona devredilecekler (yapılacak)

Şimdilik elle. Sonra kod ile halledilmeli:

1. Secret kurulumu — `setup.py` ile API üzerinden tek komut.
2. Pages kontrolü — workflow içinde `configure-pages` zaten var, ilk kurulum elle kaldı.
3. Repo oluşturma — fine-grained token repo açamıyor, klasik token (`repo`+`workflow`) gerekiyor.

## İlk CI çalıştırmasında çıkan hatalar (düzeltildi)

1. `can't compare offset-naive and offset-aware datetimes` — bazı RSS feed'leri saat dilimi
   olmayan tarih veriyor. Çözüm: `topla.tarih()` ve `sistem._oku()` tarihleri UTC'ye sabitliyor,
   `kumele()` karşılaştırmadan önce normalize ediyor.
2. `no such table: icerik` — `icerik.zenginlestir()` başka modülün bağlantısıyla çağrılıyordu,
   tablo yoktu. Çözüm: fonksiyon kendi tablosunu `CREATE TABLE IF NOT EXISTS` ile açıyor.
3. `git add site out` → `out/` .gitignore'da olduğu için exit 1. Çözüm: sadece `site` ekleniyor.

## Bilinen tuzaklar

- GitHub Actions workflow dosyası değiştiren push için token'da `workflow` izni şart.
- Fine-grained PAT repo oluşturamaz: `POST /user/repos` → 403.
- `gh auth login` token'da `read:org` istiyor; yoksa secret'lar curl + PyNaCl ile yazılmalı.
- Pages ücretsiz planda yalnızca public repoda çalışır.
- Başarısız bir koşuyu "rerun" etmek `github-pages` artifact'ini ikinci kez üretir ve
  `deploy-pages` "Multiple artifacts" hatası verir. Çözüm: rerun yerine yeni `workflow_dispatch` tetikle.
- Groq ücretsiz katman: **100 istek/gün**, 8.000 token/dakika. Gemini 2.0 Flash: 1.500 istek/gün.
- `gemini-2.5-flash` ücretsiz katmanda 250 istek/gün — bülten için yetmez.
- AI_LIMIT=0 sınırsız demek, dikkat: bütün bülteni tek çalıştırmada yazar.

## Test

```bash
python3 sistem.py --bir-kez                    # tarama
python3 sistem.py --yayinla --dilim 19         # bülten
AI_LIMIT=3 python3 sistem.py --yayinla --dilim 19   # hızlı test
```

## Site tasarımı (16 Aralık 2026)

Bülten sayfası düzeni:

- Masaüstünde iki sütun: 660px içerik + 232px bölüm dizini (1000px altında tek sütun).
- Üst çubuk: marka, ülke seçici (TR/DE/NL), tarih. Altında yapışkan bölüm menüsü.
- İlk bölüm açık gelir; kapalı bölümler ilk 3 başlığı önizleme olarak gösterir.
- Manşet görseli en fazla 400px yüksekliğinde.
- Tüm iç bağlantılar göreli (`../../haber/...`) — hem github.io hem papixnews.com.tr üzerinde çalışır.
  Yalnızca canonical/og:url alanları alan adını kullanır.

Dilim eşlemesi (TR saati): 08-11 → `08`, 12-18 → `12`, 19-23 → `19`, diğer → `24`.
Elle tetiklemede de son tamamlanmış dilim seçilir.

## Tasarım sadeleştirmesi (16 Aralık 2026, ikinci tur)

Kullanıcı isteğiyle kaldırıldı:
- "Sizin için seçtik — N haber" satırı
- Bölüm başlıklarındaki "6 haber" sayaçları
- Ülke seçici (TR/DE/NL) — üç ülke ayrı site olarak duruyor, sayfa içi geçiş yok
- Reklam yer tutucuları
- Yan sütundaki "Her gün 4 bülten" notu
- Tüm ince ayırıcı çizgiler (header, nav, bölüm, haber, aside, footer, kaynaklar)

Kalan küçük yazılar bilinçli: kaynak adı (güvenilirlik) ve yan sütun haber sayıları.

## Yayın yöntemi değişti: gh-pages dalı

`actions/deploy-pages` artefakt yarışı yüzünden rastgele düşüyordu ("Found 0 artifacts").
Yeni düzen:

- Yayın işi `peaceiris/actions-gh-pages@v4` ile `site/` klasörünü `gh-pages` dalına atıyor.
- Pages kaynağı: `gh-pages` dalı, kök dizin, `build_type: legacy`.
  (build_type "workflow" kalırsa dal içeriği yayınlanmaz — bu tuzağa dikkat.)
- `.nojekyll` var; Jekyll çalışmıyor.
- Push adımına 3 denemeli tekrar eklendi (GitHub ara sıra "commit_refs_rules" hatası veriyor).

## Stil tek dosyada

Tüm sayfalar `site/style.css` dosyasını kullanıyor (`../../style.css`). Tasarım değişikliği
için tek dosya yeterli; arşiv sayfaları da anında güncellenir. Sayfaların içine CSS gömülmüyor.

## 16 Aralık 2026 — üçüncü tur

- "Gözden Kaçmasın": bülten sayfasında 2-3 kart; görsel solda, kırmızı panel sağda,
  "Haberi görüntüle →" düğmesi. Görseli olan haberlerden seçilir.
- "Görüşler ne dedi": haber sayfasında iki yayının özeti yan yana. `_kamp()` ile
  iktidar/muhalefet çizgisinden birer yayın seçilir; yoksa ilk iki yayın.
  Kapsam şu an düşük (%7): kümeleme 2+ yayın bulmayı gerektiriyor.
- "kaynak" kelimesi görünen metinden kaldırıldı (`_t()` sözlüğü). CSS sınıf adlarında
  (`class="kaynak"`) duruyor, görünmüyor.

## Yol haritasi (durum)

| # | Adim | Durum |
|---|------|-------|
| 1 | Tasarim temizligi (kucuk yazilar, cizgiler, ulke secici) | bitti |
| 2 | "Gozden Kacmasin" kartlari + "Haberi goruntule" dugmesi | bitti |
| 3 | "kaynak" kelimesinin gorunen metinden kaldirilmasi | bitti |
| 4 | "Gorusler ne dedi" (iki yayin yan yana) | bitti, kapsam %7 |
| 5 | Logo: nokta yerine serif kelime markasi | bitti |
| 6 | Gorsel boyutlari (kart 150px, kucuk gorsel 86px, manset 400px) | bitti |
| 7 | Tam metin cekme (RSS ozeti yerine sayfa metni) | bekliyor |
| 8 | Gorsel arama: birincil kaynagin og:image'i | bitti |
| 9 | Kumeleme gevsetme ("Gorusler" kapsamini artirmak icin) | bekliyor |
| 10 | Video eslestirme (YouTube anahtari gerek) | bekliyor |
| 11 | Yayin adlarinin siteden kaldirilmasi | bitti |
| 12 | Filigranli ajans gorsellerinin elenmesi | bitti |
| 13 | Gorsel kurali: once birincil kaynak fotografi, yoksa ajans | bitti |

### Gorsel kurali

1. RSS gorseli varsa ve ajans degilse o kullanilir.
2. Yoksa haber sayfasindan `og:image` cekilir (topla.og_gorsel, 6 sn, papix.db `gorsel` tablosunda onbellek).
3. Ikisi de yoksa ajans gorseli bile kabul (kullanici karari).
4. 403 veren siteler (orn. dunya.com) gorsel vermez; o haber gorselsiz kalir.

### Logo ve altbilgi (16 Aralik)

- Logo: kirmizi kare icinde "P" + serif "Papix" + kirmizi italik "News".
- Logo tiklaninca o ulkenin guncel bulteni acilir (`../../bulten/<yol>/`).
  Onceden kok dizine (`site/index.html` = "ulke sec") gidiyordu; kullanici istemedi.
- Altbilgi notu: "Haberler olusturulurken butun yayinlara soz hakki taninir."

### Reklam yuvalari (16 Aralik)

`sayfa_bulten.REKLAM` sozlugu: {"ust", "liste", "yan", "haber"}.
Deger bos ise yer tutucu kutu basilir; doldurulunca gercek reklam kodu basilir.

- `ust`   : bulten, main basinda tam genislik (min 104px)
- `liste` : bulten, 3. bolumden sonra (min 120px)
- `yan`   : bulten, sag sutunda Bolumler altinda (min 250px)
- `haber` : haber sayfasi, 2. paragraftan sonra (min 250px)

CSS: `.reklam`, `.reklam.ust/.liste/.yan/.haber`, `.retiket`, `.rbos`.

### Sekmeli ana sayfa (16 Aralik)

- Her bolum kendi mansetiyla acilir: `.ust` blogu bolumun icine tasindi.
  i==0 ise global manset (bolum == "MANŞET") kullanilir, digerlerinde bolumun ilk haberi.
- Bolumler `display:none`, secilen `.acik` olur; nav `bolumAc(id, this)`.
- `scroll-margin-top:112px` (sabit baslik + nav payi).
- Gundemdekiler: satir degil, `.trendler span` etiketleri; Latin disi (Arap/Kiril/Ibrani) elenir.

### Haber listesi kartlari (16 Aralik)

`.haber` artik kart: sol resim (108x96), sag baslik, yumusak zemin `#FAF8F3`,
radius 14, satirlar arasi 10px. Hover: beyaz + hafif golge.

### Gozden Kacmasin her bolumde (16 Aralik)

Global blok kaldirildi. Her `.bolum` icinde kendi kacmasin blogu var:
bolumun sonundaki gorselli 2 haber kart olarak cikar, listeden dusulur.
Bolum 4'ten az habere sahipse blok basilmaz.

### Sekme yenilemede korunuyor (16 Aralik)

Sekme secilince `history.replaceState` ile `#b-<kimlik>` yazilir; sayfa acilisinda
`bolumGeri()` hash'i okuyup o bolumu acar. `hashchange` de dinlenir (geri/ileri).
Yenileme artik Turkiye'ye atmiyor.

### Ozet temizligi (16 Aralik)

`_ozet_temiz()`: ozet ilk 2 cumlede toplanir, 300 karakteri asarsa kelime
sinirinda kesilip "…" eklenir. Baslik yigini halinde gelen ozetler boylece
tek paragrafa iner. Manset 2 cumle, haber sayfasi 3 cumle (320 karakter).

### Tum dilimleri tazeleme (16 Aralik)

`workflow_dispatch` girdisi `dilim` = `all` ise 08 12 19 24 sirayla yeniden
yayinlanir; o gun var olmayan dilim atlanir. Job suresi 45 dk.
Manset basligi `.ust h2` ile 3 satirla sinirli.

### Logo / yer tutucu gorsel eleme (16 Aralik)

`gorsel_uygun()` adreste dummy, default, placeholder, no-image, logo, fallback
gecen gorselleri eler. `gorsel_icerik_iyi()` indirip bakar: 480x240 alti,
en-boy 2.6 ustu ya da tek rengin %40'i gecen gorseller logo sayilir.
Gorsel onbellegi `gorsel_v2` tablosunda (eski kayitlar yeniden denetlenir).

### Mobilde bolum secici (16 Aralik)

760px altinda ust sekmeler gizlenir, yerine tam genislikte `<select id="bolumSec">`
gelir. Secim `bolumAc`/`bolumGeri` ile iki yonlu esitlenir. Masaustunde select
gizli, sekme seridi aynen durur.

### Bolum secici basliga tasindi (16 Aralik)

Sekme seridi tamamen kaldirildi. Basligin saginda sade "Bolum adi ⌄" dugmesi
var; tiklayinca sagdan hizali panel acilir (ad + haber sayisi). Yan kolondaki
"Bolumler" listesi de kaldirildi, ayni isi iki yerde yapmiyoruz.
Ingilizce metin filtresi: `topla.dil_uygun()` TR bulteninde Ingilizce orani
%12'yi gecen haberleri eler (BBC/Sky spor kaynaklari icin).

### Kalan bolumler birlestirildi (16 Aralik)

TR bulteninde "Kalan En Iyi Haberler", "En Eglenceli", "En Ilginc" kaldirildi;
yerine tek "KALAN HABERLER" bolumu var (`kural: kalan`). Secici panelinde haber
sayilari artik yazilmiyor.

### AdSense (16 Aralik)

Yayinci kimligi: `ca-pub-7811678155462430`. Yukleyici script su dort yerde:
bulten sayfalari ve haber sayfalari (`sayfa_bulten.py`, `ADSENSE` sabiti),
ulke giris sayfalari ve kok index (`sayfa_uret.py`). Reklam kutulari hala
yer tutucu; gercek reklam icin ya AdSense panelinden "Auto ads" acilir ya da
slot kimligi (`data-ad-slot`) verilip `<ins class="adsbygoogle">` yazilir.

### AdSense dogrulama (16 Aralik)

`papixnews.com.tr/.de/.nl` alan adlari kayitli degil, DNS yok. Canonical ve
og:url artik gercek adresi gosteriyor: `https://naberlo627-cyber.github.io/papix-news`.
`site/ads.txt`, `site/robots.txt`, `site/sitemap.xml` eklendi. AdSense'te
dogrulanacak adres canli olan github.io adresi olmali; alan adi alinirsa
ulkeler.json'daki `domain` tek satirda geri cevrilir.

### Kok alan adi acildi (16 Aralik)

`naberlo627-cyber/naberlo627-cyber.github.io` deposu acildi; artik
`https://naberlo627-cyber.github.io/` adresi bize ait: AdSense kodu kok
sayfada, `ads.txt` alan adinin kokunde (`/ads.txt`). AdSense'te dogrulanacak
site `naberlo627-cyber.github.io` (kok), `.../papix-news` degil.
Icerik hala `/papix-news/` altinda.

### Politika sayfalari (16 Aralik)

Kok depoda `hakkinda.html`, `gizlilik.html`, `iletisim.html` var; hepsi
`https://naberlo627-cyber.github.io/...` altinda. Bulten ve ulke sayfalarinda
altbilgi bu uc sayfaya baglaniyor. AdSense onayi icin gerekli.

### Bulten saati ve gundem duzeni (17 Aralik)

Saat secimi `header`dan cikti, sayfa sonuna tasindi: `GUNUN BULTENLERI`
etiketli ince cizgi, saatler sagda, secili olan alti cizili. Kutu/hap yok,
ama her saatin dokunma alani 44px (`min-height`). CSS `box-shadow:inset` ile
alt cizgi ciziliyor, ayri eleman yok.

`GUNDEMDEKILER` hap bulutundan numarali iki kolon listeye gecti (`.gundem`,
`columns:2`, ince ayrac cizgileri, 640px altinda tek kolon). Basliklar
`_trend_ad()` ile ilk harf buyutuluyor (Turkce i/ı icin `_TR_HARF` cevirisi)
ve ` - ` uzun tireye cevriliyor.

`CSS_SURUM` 6. Sayfalar statik uretildigi icin bugunun dosyalari da ayni
duzene elle cevrildi (`/tmp/gundem_cevir.py`).

### Metin duzeltmesi (17 Aralik)

Altbilgideki "butun yayinlara soz hakki taninir" cumlesi kaldirildi; yerine
"Haberler kamuya acik yayinlardan derlenir, yapay zeka ile ozetlenir; her
haberde kaynak baglantisi verilir." geldi. 40 bulten sayfasinda ayni sekilde
degistirildi.

Makale icindeki "Halk ne ariyor" bolumu "Ilgili aramalar" oldu: uydurma ozet
cumlesi ("Halk en cok ... diye ariyor") atildi, gri hap cipler yerine tek
satir, orta noktayla ayrilmis sade liste (`.aramalar`, `.alt-baslik`).
88 + 40 haber sayfasi elle cevrildi. Yer tutucu gorsel rengi #f2f2f7 yerine
palete uygun #EDE8DC. CSS_SURUM 7.

Kok depoda `hakkinda.html` ve `iletisim.html` bastan yazildi: somut bilgi
(kac bulletin, hangi ulke, kaynaklar nereden, yapay zeka ne yapiyor, gelir
modeli). "Neler icin yazabilirsiniz" basligi "Konular" oldu. `gizlilik.html`
ve kok `index.html` icindeki jargon cumleleri duzeltildi.

### Saat secimi dort dilim (17 Aralik)

`_dilimler()` artik gunun dort dilimini de yaziyor: 08, 12, 19, 24. Sayfasi
olmayan dilim `<span class="dilim yok">` olarak soluk ve tiklanamaz cikiyor;
aktif dilim de baglanti degil `<span class="dilim on">`. Blok gorunurluk
kosulu `count("<a") > 1` yerine `count('class="dilim') > 1`; yoksa tek
baglanti kalinca blok kayboluyordu. `.dilim.yok` rengi rgba(20,17,14,.28).
CSS_SURUM 8, eski v5/v7 referanslari topluca 8'e cekildi.

### Alinti blogu (17 Aralik)

Makale altinda, haberin icinde gecen bir soz varsa kisinin vesikaligi, adi,
gorevi ve sozun kendisi cikiyor (`<figure class="alinti">`). Soz yoksa blok
yok. Iki yol var: `alinti.kural_ile()` tirnak icindeki sozu ve "Unvan Ad,
“soz” dedi" kalibini arar; bulamazsa `alinti.model_ile()` ayni isi modele
sorar. Modelin dondurdugu soz kaynak metinde birebir gecmiyorsa atilir, yani
uydurma soz giremez. Vesikalik Vikipedi'den, yoksa bas harf rozeti.
Sonuclar `out/alintilar.json`, vesikaliklar `out/portreler.json` icinde
tutuluyor (ikisi de depoya girmiyor). CSS_SURUM 10.

Iki tur kart var: `soz` (dogrudan alinti, etiket "Alinti") ve `ifade`
("Bakan X, ... belirtti" gibi dolayli aciklama, etiket "Aciklama"). Tirnak
kalibi duz `"..."` isaretini de yakalar; cumle icinde gecen uzun alinti
karta tasinir. Kart, adi baslikta gecen kisiyi tercih eder. DE/NL sayfalarda
`ai_metin` Turkce oldugu icin oradan alinti alinmaz, yalniz ozet/paragraf/
kaynak ozetleri kullanilir; onbellek anahtari `slug:dil`.

Kapsam: 17 Aralik kosusunda 4 dilim x 3 ulke ~700 haberde 59 kart (%8).
Kapsami buyutmek icin kaynak sayfanin tam metni cekilmeli.

Bu sirada `_t()` icindeki kaynak->haber degisimi kelime sinirina alindi;
"kaynaklanabiliyor" gibi kelimeler "haberlanabiliyor" oluyordu.

### Tipografi (17 Aralik)
Masthead ile uyum icin basliklar ve alintilar Playfair Display (variable, 400-700,
italik dahil), govde ve arayuz Inter (400-600). Ikisi de `site/fonts/` altinda
woff2 olarak barindiriliyor (latin + latin-ext alt kumeleri, toplam ~246 KB);
Google Fonts'a calisma aninda istek atilmiyor. `style.css` basinda @font-face
kurallari, `:root` icinde `--serif` / `--sans` degiskenleri var. CSS_SURUM 12.

### Haber gorselleri (17 Aralik)
`gorsel.py` uc kademeli seciyor: elle eslesme -> kaynak fotografi -> kendi konu
kapagimiz. Kendi kapaklar `gorseller/*.svg` (14 konu: spor, savunma, ekonomi,
teknoloji, yapay_zeka, otomotiv, enerji, saglik, egitim, siyaset, dunya, kultur,
bilim, genel); krem zemin, ince izgara, kirmizi serit ve cizgi ikon. Konu once
`kategori_ad` ile, yoksa basliktaki kelimelerle (kelime sinirli) bulunuyor.

Kendi fotografi koymak icin: dosyayi `gorseller/` icine at (jpg/png/svg/webp),
`gorseller/eslesme.json` icine `{"apple": "gorseller/apple.jpg"}` ekle. Anahtar
baslik/ozette geciyorsa o gorsel kullanilir; slug ile de eslesir
(`{"3e418f6890": "gorseller/siper.jpg"}`). `_kural` anahtari varsayilani
belirler: `"konu"` (kendi kapaklarimiz, mevcut) veya `"kaynak"` (buyuk ve yer
tutucu olmayan kaynak fotografi varsa onu kullan).

### Gunluk ana sayfa (17 Aralik)
`sayfa_bulten.anasayfa(ulke, gun)` her yayindan sonra `site/<kod>/index.html`
dosyasini yeniden uretir: gunun son diliminden manset, gunun butun dilimlerinden
bolum cesitlendirmeli 9 haber, bulten saati baglantilari ve son 8 gunun arsivi.
Eski statik tanitim sayfasinin (`sayfa_uret.py`) yerini alir; `sayfa_uret.py`
artik kullanilmiyor.

`sayfa_bulten.sitemap()` her yayinda `site/sitemap.xml` dosyasini butun
sayfalardan yeniden uretir (lastmod dosya tarihinden).

### Gercek fotograf onceligi (19 Aralik)
`gorsel.sec()` sirasi: elle eslesme -> haberin kaynak gorseli -> basliktaki
kisi/kurumun Vikipedi fotografi -> kendi konu kapagi. Vikipedi adaylari
`_adaylar()` ile baslik+ozetten cikarilir; tek kelimelik adlar yalnizca
apostrof, iki kez gecme veya MARKA listesinde olma kosuluyla kabul edilir.
Sonuclar `gorseller/varliklar.json` onbelleginde tutulur (depoya girer).
Gorseller `referrerpolicy="no-referrer"` ile cagrilir, yuklenmezse konu
kapagina duser.
