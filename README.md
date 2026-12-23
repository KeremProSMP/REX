# REX AI 3.1

REX 3.1, REX Studios tarafından geliştirilen Türkçe masaüstü asistanıdır. Yenilenen arayüzünde Sohbet, Araçlar, Ayarlar ve Hakkında bölümleri bulunur.

## Arayüz 3.1\n- Sol gezinme menüsü: Sohbet, Araçlar, Ayarlar ve Hakkında.\n- Hızlı işlem kartları ve daha düzenli sohbet ekranı.\n- Sayfalar arasında geçerken sohbet geçmişi korunur.\n- REX Studios markalaması.\n\n## Özellikler
- Türkçe odaklı, akış tabanlı ses tanıma (turkish-stt v2).
- Ses tanıma CPU üzerinde ve çevrimdışı çalışır; model ilk kullanımda yaklaşık 68 MB olarak indirilir.
- Yerel sesli yanıt (pyttsx3).
- Bilgi bankasında cevap bulunamazsa DuckDuckGo üzerinden web araması yapar ve sonuç bağlantılarını gösterir.
- En fazla dört arama sonucu, kısa açıklama ve kaynak URL'si.
- İzinli uygulamaları açma ve Windows klasörlerine erişim.
- Google / YouTube açma ve arama yapma.
- Windows oturumunu kilitleme.
- Her bilgisayar işlemi gerçekleşmeden önce kullanıcıdan açık onay alınır.

## Geliştirme ortamında çalıştırma
Python 3.11 önerilir.

    python -m pip install -r requirements.txt
    $env:PYTHONPATH = "model"
    python model/desktop.py

## İlk sesli kullanım
İlk sesli kullanımda Türkçe model Hugging Face üzerinden otomatik indirilir (yaklaşık 68 MB). Sonraki açılışlarda yerel önbellekten yüklenir. Windows mikrofon izninin açık olduğundan emin ol.

## İnternet araştırması
REX önce yerel bilgi bankasını kontrol eder. Uygun cevap bulamazsa internet araması yapar. Bulduğu başlıkları, kısa açıklamaları ve kaynak URL'lerini sohbet penceresinde gösterir. İnternet araması için bağlantı gerekir; ses tanıma modeli indirildikten sonra çevrimdışı da çalışabilir.

## Testler
    $env:PYTHONPATH = "model"
    python -m unittest discover -s tests -v

## Güvenlik
PC kontrolü yalnızca kodda izin verilen eylemleri çalıştırır. Serbest PowerShell/CMD komutu çalıştırma veya dosya silme özelliği yoktur. Her eylem onay penceresinden geçmelidir.

## Ses modeli lisansı
Türkçe STT modeli ve paketinin lisansı mihu Community License'dır. Kullanım ve dağıtım koşulları için:
https://github.com/mihu-ai/turkish-stt
