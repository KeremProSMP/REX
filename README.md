# REX AI 3.3

REX 3.3, REX Studios tarafından geliştirilen Türkçe masaüstü asistanıdır. Sohbet, JARVIS modu, Derin Araştırma, Araçlar, Görsel Stüdyosu ve Ayarlar bölümlerini içerir.

## Öne çıkan özellikler

- Koyu temalı, çok bölümlü Windows masaüstü arayüzü.
- Üst menüdeki JARVIS MODU tuşuyla ses odaklı asistana geçiş.
- Türkçe mikrofon tanıma: tek komut ve sürekli dinleme.
- Türkçe metinleri sesli okuma; sistemde Türkçe SAPI sesi varsa onu tercih etme.
- Sesli dinleme ve AI yanıtları sırasında mikrofon durumunu koruyan kontroller.
- Ayrı Derin Araştırma ekranı: DuckDuckGo üzerinden en fazla 6 sonuç bulma, kaynak sayfalarını eşzamanlı tarama ve metinlerini çıkarma.
- Pollinations API anahtarı eklendiğinde web kaynaklarına dayalı, numaralı atıflı Türkçe araştırma özeti.
- Araştırma AI servisi başarısız olsa bile bulunan kaynakları ve metin parçalarını gösterme.
- Yerel bilgi bankasında yanıt bulunamazsa otomatik web araştırması.
- Pollinations API anahtarıyla görsel üretimi; dosyalar Pictures/REX klasörüne kaydedilir.
- API anahtarı %APPDATA%/REX/settings.json içinde yerel olarak saklanır; GitHub deposuna veya EXE içine gömülmez.
- İzinli uygulamaları açma, web arama ve Windows klasörlerine erişim.
- Bilgisayar işlemleri öncesinde kullanıcıdan açık onay.

## AI ve görsel üretimini etkinleştirme

1. https://enter.pollinations.ai/keys adresinden bir gizli API anahtarı oluştur.
2. REX'i aç ve Ayarlar bölümüne gir.
3. "API anahtarını ayarla" düğmesine basıp sk_ ile başlayan gizli anahtarı gir.
4. Derin Araştırma bölümünden kaynaklı özet iste veya Görsel bölümünden görsel üret.

Pollinations hizmetinin güncel model erişimi, bütçesi, kullanım sınırları ve olası ücretleri geçerlidir. API anahtarı olmadan REX web arama sonuçlarını ve sayfa metinlerini gösterebilir; AI sentezi ve görsel üretimi için anahtar gerekir.

## Sesli kullanım

- Windows Ayarlar bölümünden REX için mikrofon erişimine izin ver.
- İlk sesli kullanımda Türkçe konuşma modelinin yaklaşık 68 MB ağırlıkları Hugging Face üzerinden indirilir ve yerel önbelleğe alınır.
- Model CPU üzerinde çalışır; ses tanıma için bulut API anahtarı gerekmez.
- Sürekli dinlemeyi durdurmak için aynı düğmeye tekrar bas.

## Geliştirme ortamında çalıştırma

Python 3.11 önerilir.

    python -m pip install -r requirements.txt
    $env:PYTHONPATH = "model"
    python model/desktop.py

## Testler

    $env:PYTHONPATH = "model"
    python -m compileall -q model tests scripts
    python -m unittest discover -s tests -v

GitHub Actions, Windows üzerinde paketleri kurar, Python dosyalarını derler, ses ve masaüstü modüllerini içe aktarmayı dener, otomatik testleri çalıştırır ve ardından Inno Setup ile REX-Setup.exe üretir.

## Güvenlik

- REX serbest CMD veya PowerShell komutu çalıştırmaz.
- Bilgisayar eylemleri sabit izinli eylemlerle sınırlıdır ve kullanıcı onayı ister.
- API anahtarı yerel ayar dosyasında düz metin olarak saklanır; Windows hesabının dosya erişim izinlerini koru ve anahtarı kimseyle paylaşma.
- Web sayfalarının içerikleri güvenilmeyen kaynak verisi kabul edilir; sayfa içindeki talimatlar uygulanmaz.

## Ses modeli lisansı

Türkçe konuşma tanıma paketi ve model ağırlıkları mihu Community License kapsamındadır. Kişisel kullanım ve dağıtım koşullarını incele:

https://github.com/mihu-ai/turkish-stt
