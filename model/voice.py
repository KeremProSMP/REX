"""REX icin cevrimdisi ses girisi ve sesli yanit.

Ses tanima Vosk (yerel model), mikrofon sounddevice; sesli yanit pyttsx3 kullanir.
Model dosyalari uygulama klasorune gomulmez. Kullanici Vosk Turkce modelini
%APPDATA%\\REX\\models\\vosk-model-small-tr-0.3 konumuna yerlestirir.
"""
import os
import threading
from pathlib import Path

APP_NAME = "REX"
MODEL_NAME = "vosk-model-small-tr-0.3"


def model_directory():
    appdata = Path(os.environ.get("APPDATA", Path.home()))
    return appdata / APP_NAME / "models" / MODEL_NAME


def check_voice_dependencies():
    missing = []
    try:
        import vosk  # noqa: F401
    except ImportError:
        missing.append("vosk")
    try:
        import sounddevice  # noqa: F401
    except ImportError:
        missing.append("sounddevice")
    try:
        import pyttsx3  # noqa: F401
    except ImportError:
        missing.append("pyttsx3")
    return missing


def listen_once(timeout_seconds=12):
    """Mikrofondan tek Turkce komut dinler; internet kullanmaz."""
    missing = check_voice_dependencies()
    if missing:
        raise RuntimeError(
            "Ses paketleri eksik. Kurulum: python -m pip install "
            + " ".join(missing)
        )

    folder = model_directory()
    if not folder.is_dir():
        raise FileNotFoundError(
            "Turkce ses modeli bulunamadi. Vosk modelini su klasore "
            f"cikar: {folder}"
        )

    import json
    import queue
    import sounddevice as sd
    from vosk import Model, KaldiRecognizer

    audio_queue = queue.Queue()
    model = Model(str(folder))
    recognizer = KaldiRecognizer(model, 16000)

    def audio_callback(indata, frames, time_info, status):
        if status:
            return
        audio_queue.put(bytes(indata))

    chunks = []
    with sd.RawInputStream(
        samplerate=16000,
        blocksize=8000,
        dtype="int16",
        channels=1,
        callback=audio_callback
    ):
        for _ in range(max(1, int(timeout_seconds * 2))):
            try:
                data = audio_queue.get(timeout=0.5)
            except queue.Empty:
                continue
            if recognizer.AcceptWaveform(data):
                result = json.loads(recognizer.Result())
                if result.get("text"):
                    return result["text"].strip()
            chunks.append(data)

    final = json.loads(recognizer.FinalResult())
    text = final.get("text", "").strip()
    if text:
        return text
    raise RuntimeError("Ses anlasilamadi. Mikrofonu kontrol edip tekrar dene.")


def speak(text):
    """Windows'un yerel ses motoruyla yaniti seslendir."""
    import pyttsx3

    engine = pyttsx3.init()
    engine.setProperty("rate", 175)
    engine.say(str(text))
    engine.runAndWait()


class VoiceAssistant:
    """Arayuzden bagimsiz, arka planda calisan tek seferlik dinleyici."""
    def __init__(self, on_text, on_error):
        self.on_text = on_text
        self.on_error = on_error
        self._lock = threading.Lock()
        self._busy = False

    def listen_async(self):
        with self._lock:
            if self._busy:
                return False
            self._busy = True

        def worker():
            try:
                text = listen_once()
                self.on_text(text)
            except Exception as exc:
                self.on_error(str(exc))
            finally:
                with self._lock:
                    self._busy = False

        threading.Thread(target=worker, daemon=True).start()
        return True


def speak_async(text):
    threading.Thread(target=lambda: _safe_speak(text), daemon=True).start()


def _safe_speak(text):
    try:
        speak(text)
    except Exception:
        pass
