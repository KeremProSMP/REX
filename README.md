# REX AI 3.2

REX 3.2, REX Studios tarafından geliştirilen Türkçe masaüstü asistanıdır. Sohbet, Araçlar, Görsel Stüdyosu, Ayarlar ve Hakkında bölümleri bulunur.

## Özellikler
- Yenilenmiş koyu temalı çok bölümlü masaüstü arayüzü.
- Türkçe ses tanıma ve yerel sesli yanıt.
- Yerel bilgi bankası eşleşmezse DuckDuckGo ile web araması.
- Bulunan web sayfalarının içeriklerini indirme ve ilgili metinleri çıkarma.
- Pollinations API anahtarı eklenirse kaynakları kullanan AI araştırma özeti.
- Pollinations API anahtarıyla metinden görsel üretimi; dosyalar Resimler/REX klasörüne kaydedilir.
- API anahtarı yalnızca Windows kullanıcısının %APPDATA%/REX/settings.json dosyasında saklanır; GitHub deposuna veya EXE içine gömülmez.
- İzinli uygulamaları açma, web arama ve Windows klasörlerine erişim.
- Her bilgisayar işlemi öncesinde kullanıcıdan açık onay alınır.

## AI ve görsel üretimini etkinleştirme
1. https://enter.pollinations.ai/keys adresinden Pollinations gizli API anahtarı al.
2. REX'i aç ve Ayarlar bölümüne gir.
3. "API anahtarını ayarla" düğmesine basıp anahtarı ekle.
4. Görsel bölümünden görsel açıklaması yazıp üret.

API sağlayıcısının kullanım koşulları, erişim sınırları ve olası ücretleri geçerlidir. Anahtar eklenmezse REX web sayfalarını arayıp ilgili metinleri gösterir; otomatik AI sentezi ve görsel üretimi etkin olmaz.

## Geliştirme ortamında çalıştırma
Python 3.11 önerilir.

    python -m pip install -r requirements.txt
    $env:PYTHONPATH = "model"
    python model/desktop.py

## İlk sesli kullanım
İlk sesli kullanımda Türkçe model otomatik indirilir. Windows mikrofon izninin açık olduğundan emin ol.

## Testler
    $env:PYTHONPATH = "model"
    python -m unittest discover -s tests -v

## Güvenlik
REX yalnızca kodda izin verilen eylemleri çalıştırır. Serbest PowerShell/CMD komutu çalıştırma veya dosya silme özelliği yoktur. Her eylem onay penceresinden geçer.

## Ses modeli lisansı
Türkçe STT modelinin kullanım ve dağıtım koşulları:
https://github.com/mihu-ai/turkish-stt
