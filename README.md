# Papix News

Her sabah 08:00'de 10 haberi Telegram kanalina gonderir. Gece 00:00-07:00 arasindaki taramalardan secilir. Site ve kanal ulke bazinda ayridir.

## Yapi

| Dosya | Is |
|---|---|
| `topla.py` | RSS kaynaklarini tarar, haberleri secer, bulten yazar |
| `telegram_yayinla.py` | Bulteni Telegram'a gonderir |
| `sistem.py` | Kalici servis: 10 dakikada bir tarama, 08:00 yayin |
| `sayfa_uret.py` | Ulke sayfalarini uretir |
| `ulkeler.json` | Ulke, kaynak, kanal ve alan adi ayarlari |
| `calistir.sh` | Servisi baslatir |

## Bulten yapisi (12 bolum)

| Sira | Bolum | Kaynak |
|---|---|---|
| 1 | MANSET (Turkiye'nin en dikkat cekici haberi) | NTV, Sozcu, Hurriyet, BBC Turkce |
| 2 | TURKIYE | ayni kaynaklar |
| 3 | DUNYA | NTV Dunya, Hurriyet Dunya, Sozcu Dunya |
| 4 | EKONOMI | Bloomberg HT, Dunya, NTV Ekonomi |
| 5 | YAPAY ZEKA | Webrazzi, DonanimHaber, ShiftDelete, The Verge |
| 6 | SPOR | Hurriyet Spor |
| 7 | DUNYA SPORU | NTV Spor |
| 8 | MAGAZIN | Sozcu Magazin, Milliyet Magazin |
| 9 | EGITIM & SAGLIK | Hurriyet Egitim, NTV Saglik |
| 10 | KALAN EN IYI HABERLER | tum alanlar |
| 11 | EN EGLENCELI | anahtar kelime |
| 12 | EN ILGINC | anahtar kelime |

Her bolumden tek haber. Manset, Turkiye havuzundaki en yuksek puanli haberdir.
Puan: tazelik + gece penceresi (00:00-07:00) + alan agirligi + baslik kalitesi.

## Kurulum

1. Telegram'da kanali ac, botu yonetici yap.
2. Bu depoda **Settings → Secrets and variables → Actions** altina ekle:
   - `TELEGRAM_BOT_TOKEN`
   - `TELEGRAM_CHAT_ID_TR`
   - `TELEGRAM_CHAT_ID_DE`
   - `TELEGRAM_CHAT_ID_NL`
3. **Actions** sekmesinden `Papix News bulten` is akisini calistir.

Zamanlama (UTC): `05:00` Turkiye, `07:00` Almanya ve Hollanda.

## Yerel calistirma

```bash
cp .env.example .env      # token ve kanal id'lerini doldur
./calistir.sh             # servis olarak baslat
python3 sistem.py --durum # durum
python3 sistem.py --yayinla
```

## Notlar

- Haberler yalnizca RSS kaynaklarindan alinir, kaynak baglantisi bultende verilir.
- Ayni haber iki kez yayinlanmaz (baslik benzerligi ile ayiklanir).
- Silah, siddet ve kaza haberleri elenir.

## Guvenlik

- Token ve kanal id'leri kodda tutulmaz. Yerelde `~/.papix/env` (600 izin), sunucuda GitHub Secrets.
- Web sunucusu yalnizca `site/` klasorunu servis eder; `.env`, veritabani ve loglar web kokunun disindadir.
- Bulten metni HTML olarak kacislanir; baglantilar yalnizca kaynak alan adlarina kabul edilir.
- `python3 kontrol.py` depoda token/anahtar sizintisi arar ve her Actions calismasinda once kosar.
- Telegram botu kanalda yalnizca "Mesaj gonder" yetkisiyle durur.

## Kisisel bot (C)

| Dosya | Is |
|---|---|
| `bot.py` | /start, /ayarlar, /durum, /sil — alan secimi |
| `kisisel_gonder.py` | Her kullaniciya sadece sectigi alanlari gonderir |
| `out/bolumler-*.json` | Bulten bolumleri (kisisel gonderim icin) |

Akis: 08:00'de `sistem.py` bulteni uretir ve JSON yazar, `kisisel_gonder.py`
her kullaniciya kendi secimine gore mesaj atar.

Bot 7/24 calisan bir yerde durmali (GitHub Actions buna uygun degil):

```bash
python3 bot.py              # uzun anket (long polling)
python3 kisisel_gonder.py   # gunluk kisisel gonderim
```
