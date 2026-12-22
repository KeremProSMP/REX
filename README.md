# REX AI 2.5

REX, Windows icin gelistirilen Turkce masaustu asistanidir. Bu surumde sesli komut ve onayli bilgisayar kontrolu bulunur.

## Ozellikler

- Turkce metin sohbeti (yerel soru-cevap bilgi tabani).
- Vosk ile cevrimdisi Turkce ses tanima.
- Windows'un yerel ses motoruyla sesli yanit (pyttsx3).
- Izinli uygulamalari acma: Not Defteri, Hesap Makinesi, Dosya Gezgini, Paint, Gorev Yoneticisi ve Denetim Masasi.
- Bilinen klasorleri acma: Indirilenler, Masaustu, Belgeler, Resimler ve Videolar.
- Google / YouTube acma ve arama yapma.
- Windows oturumunu kilitleme.
- Her bilgisayar islemi gerceklesmeden once kullanicidan acik onay alir. REX rastgele terminal komutu calistirmaz ve dosya silme komutu sunmaz.

## Gelistirme ortaminda calistirma

Python 3.11 onerilir.

```powershell
python -m pip install -r requirements.txt
$env:PYTHONPATH = "model"
python model/desktop.py
```

## Turkce ses modelini kurma

Ses tanima tamamen yerel calisir; ilk kurulumda Turkce Vosk modeli indirilmelidir. Proje klasorunde PowerShell acip:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install-voice-model.ps1
```

Model su konuma kurulur:

```text
%APPDATA%\REX\models\vosk-model-small-tr-0.3
```

Ardindan REX'i ac. **MIKROFON** dugmesi tek komut dinler; **SUREKLI DINLE** dugmesi ise surekli dinlemeyi baslatir. Durdurmak icin **DINLEMEYI DURDUR** dugmesine bas. Ornekler:

- "Not defterini ac"
- "Hesap makinesini ac"
- "Google'da Minecraft ara"
- "YouTube'u ac"
- "Indirilenler klasorunu ac"
- "Bilgisayari kilitle"
- "Yazi yazma programini ac"
- "Internetten ucak simulasyonu bul"
- "Interneti ac"

REX komutu algiladiginda once onay penceresi gosterir. **Evet** demeden islem yapilmaz.

## Testler

```powershell
$env:PYTHONPATH = "model"
python -m unittest discover -s tests -v
```

## Guvenlik

PC kontrolu yalnizca kodda izin verilen eylemleri calistirir. Serbest PowerShell/CMD komutu calistirma, dosya silme, sifre okuma veya gizli kontrol ozelligi yoktur. Her eylem onay penceresinden gecmelidir.
