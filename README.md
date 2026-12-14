# Papix News

Her sabah 08:00'de 5 yapay zeka haberini Telegram kanalina gonderir. Site ve kanal ulke bazinda ayridir.

## Yapi

| Dosya | Is |
|---|---|
| `topla.py` | RSS kaynaklarini tarar, haberleri secer, bulten yazar |
| `telegram_yayinla.py` | Bulteni Telegram'a gonderir |
| `sistem.py` | Kalici servis: 10 dakikada bir tarama, 08:00 yayin |
| `sayfa_uret.py` | Ulke sayfalarini uretir |
| `ulkeler.json` | Ulke, kaynak, kanal ve alan adi ayarlari |
| `calistir.sh` | Servisi baslatir |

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
