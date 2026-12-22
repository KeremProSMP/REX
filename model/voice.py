"""REX yerel Turkce ses girisi ve sesli yanit."""
import os
import threading
from pathlib import Path

APP_NAME = "REX"
MODEL_NAME = "vosk-model-small-tr-0.3"
_speech_lock = threading.Lock()


def model_directory():
    appdata = Path(os.environ.get("APPDATA", Path.home()))
    return appdata / APP_NAME / "models" / MODEL_NAME


def check_voice_dependencies():
    missing = []
    for package in ("vosk", "sounddevice", "pyttsx3"):
        try:
            __import__(package)
        except ImportError:
            missing.append(package)
    return missing


def _open_recognizer():
    missing = check_voice_dependencies()
    if missing:
        raise RuntimeError("Ses paketleri eksik. Kurulum: python -m pip install " + " ".join(missing))
    folder = model_directory()
    if not folder.is_dir():
        raise FileNotFoundError(f"Turkce ses modeli bulunamadi: {folder}")
    import vosk
    return vosk.Model(str(folder))


def listen_once(timeout_seconds=12, model=None):
    """Mikrofondan tek Turkce komut dinler; internet kullanmaz."""
    import json
    import queue
    import sounddevice as sd
    from vosk import KaldiRecognizer

    model = model or _open_recognizer()
    audio_queue = queue.Queue()
    recognizer = KaldiRecognizer(model, 16000)

    def audio_callback(indata, frames, time_info, status):
        if not status:
            audio_queue.put(bytes(indata))

    with sd.RawInputStream(samplerate=16000, blocksize=8000, dtype="int16", channels=1, callback=audio_callback):
        for _ in range(max(1, int(timeout_seconds * 2))):
            try:
                data = audio_queue.get(timeout=0.5)
            except queue.Empty:
                continue
            if recognizer.AcceptWaveform(data):
                result = json.loads(recognizer.Result())
                if result.get("text"):
                    return result["text"].strip()
    final = json.loads(recognizer.FinalResult()).get("text", "").strip()
    if final:
        return final
    raise TimeoutError("Ses algilanamadi. Tekrar deneyebilirsin.")


def speak(text):
    import pyttsx3
    engine = pyttsx3.init()
    engine.setProperty("rate", 175)
    engine.say(str(text))
    engine.runAndWait()


def _safe_speak(text):
    try:
        with _speech_lock:
            speak(text)
    except Exception:
        pass


def speak_async(text):
    threading.Thread(target=_safe_speak, args=(text,), daemon=True).start()


class VoiceAssistant:
    """Tek komut veya kullanici durdurana kadar surekli dinleme."""
    def __init__(self, on_text, on_error, on_state=None):
        self.on_text = on_text
        self.on_error = on_error
        self.on_state = on_state or (lambda active: None)
        self._lock = threading.Lock()
        self._busy = False
        self._continuous = False
        self._stop_event = threading.Event()

    @property
    def is_continuous(self):
        return self._continuous

    def listen_async(self):
        with self._lock:
            if self._busy:
                return False
            self._busy = True

        def worker():
            try:
                model = _open_recognizer()
                text = listen_once(model=model)
                self.on_text(text)
            except Exception as exc:
                self.on_error(str(exc))
            finally:
                with self._lock:
                    self._busy = False

        threading.Thread(target=worker, daemon=True).start()
        return True

    def start_continuous(self):
        with self._lock:
            if self._busy:
                return False
            self._busy = True
            self._continuous = True
            self._stop_event.clear()

        def worker():
            model = None
            try:
                model = _open_recognizer()
                self.on_state(True)
                while not self._stop_event.is_set():
                    # REX kendi sesini yeni komut sanmasin diye konusmasi bitene kadar bekle.
                    with _speech_lock:
                        pass
                    if self._stop_event.is_set():
                        break
                    try:
                        text = listen_once(timeout_seconds=5, model=model)
                    except TimeoutError:
                        continue
                    if text and not self._stop_event.is_set():
                        self.on_text(text)
            except Exception as exc:
                self.on_error(str(exc))
            finally:
                with self._lock:
                    self._continuous = False
                    self._busy = False
                self.on_state(False)

        threading.Thread(target=worker, daemon=True).start()
        return True

    def stop_continuous(self):
        if not self._continuous:
            return False
        self._stop_event.set()
        return True
