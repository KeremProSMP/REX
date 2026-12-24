"""REX Turkish offline streaming speech recognition."""
import os, queue, threading, time, sys
from pathlib import Path
APP_NAME = "REX"
_model_lock = threading.Lock()
_speech_lock = threading.Lock()
_streaming_engine = None
_null_streams = []

def _ensure_console_streams():
    """PyInstaller --windowed sets stdout/stderr to None; native audio runtimes may call .write()."""
    global _null_streams
    if sys.stdout is None:
        stream = open(os.devnull, "w", encoding="utf-8")
        _null_streams.append(stream)
        sys.stdout = stream
    if sys.stderr is None:
        stream = open(os.devnull, "w", encoding="utf-8")
        _null_streams.append(stream)
        sys.stderr = stream


def _prepare_model_cache():
    cache = Path(os.environ.get("APPDATA", Path.home())) / APP_NAME / "models" / "huggingface"
    cache.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("HF_HOME", str(cache))
    os.environ.setdefault("HF_HUB_CACHE", str(cache / "hub"))

def _check_packages(packages):
    missing = []
    for package in packages:
        try:
            __import__(package)
        except Exception:
            # Native audio packages can fail with OSError when a DLL is missing.
            missing.append(package)
    return missing


def check_voice_dependencies():
    """Dependencies required for microphone input and Turkish speech recognition."""
    return _check_packages(("mihu_stt", "sounddevice"))


def check_tts_dependencies():
    """Text-to-speech is checked separately so a TTS issue cannot disable the mic."""
    return _check_packages(("pyttsx3",))

def _get_streaming_engine():
    global _streaming_engine
    if _streaming_engine is not None: return _streaming_engine
    with _model_lock:
        if _streaming_engine is not None: return _streaming_engine
        _ensure_console_streams()
        _prepare_model_cache()
        missing = check_voice_dependencies()
        if missing: raise RuntimeError("Türkçe ses paketleri eksik: " + ", ".join(missing) + ". REX'in güncel kurulumunu yükle.")
        try:
            import mihu_stt
            _streaming_engine = mihu_stt.StreamingSTT(itn=True)
        except Exception as exc:
            raise RuntimeError("Türkçe ses motoru başlatılamadı. İlk kullanımda internet bağlantısı gerekir. Ayrıntı: " + str(exc)) from exc
    return _streaming_engine

def listen_once(timeout_seconds=20, model=None, stop_event=None):
    import sounddevice as sd
    engine = _get_streaming_engine()
    audio_queue = queue.Queue(maxsize=80)
    latest_text = ""
    def audio_callback(indata, frames, time_info, status):
        if status: return
        try: audio_queue.put_nowait(bytes(indata))
        except queue.Full: pass
    try:
        stream = sd.RawInputStream(samplerate=16000, blocksize=1600, dtype="int16", channels=1, callback=audio_callback)
        with stream:
            started = time.monotonic()
            while time.monotonic() - started < timeout_seconds:
                if stop_event is not None and stop_event.is_set(): return ""
                try: pcm16 = audio_queue.get(timeout=0.2)
                except queue.Empty: continue
                text, is_final = engine.accept_pcm16(pcm16, sample_rate=16000)
                if text: latest_text = text.strip()
                if is_final and latest_text: return latest_text
    except Exception as exc:
        if stop_event is not None and stop_event.is_set(): return ""
        raise RuntimeError("Mikrofon açılamadı. Windows mikrofon iznini ve giriş aygıtını kontrol et. Ayrıntı: " + str(exc)) from exc
    if latest_text: return latest_text
    if stop_event is not None and stop_event.is_set(): return ""
    raise TimeoutError("Ses algılanamadı. Biraz daha net ve mikrofona yakın konuş.")

def speak(text):
    """Speak Turkish text; prefer an installed Turkish SAPI voice when available."""
    import pyttsx3

    engine = pyttsx3.init()
    engine.setProperty("rate", 175)
    try:
        voices = engine.getProperty("voices") or []
        for voice in voices:
            identity = " ".join((
                str(getattr(voice, "id", "")),
                str(getattr(voice, "name", "")),
                " ".join(
                    item.decode("utf-8", "ignore") if isinstance(item, bytes) else str(item)
                    for item in (getattr(voice, "languages", []) or [])
                ),
            )).casefold()
            if "turkish" in identity or "türk" in identity or "tr-tr" in identity:
                engine.setProperty("voice", voice.id)
                break
    except Exception:
        # Voice metadata differs between SAPI and other speech backends.
        pass
    engine.say(str(text))
    engine.runAndWait()

def _safe_speak(text, on_done=None):
    try:
        with _speech_lock: speak(text)
    except Exception: pass
    finally:
        if on_done:
            try: on_done()
            except Exception: pass

def speak_async(text, on_done=None):
    threading.Thread(target=_safe_speak, args=(text,on_done), daemon=True).start()

class VoiceAssistant:
    """Tek komut veya kullanıcı durdurana kadar sürekli dinleme."""
    def __init__(self, on_text, on_error, on_state=None):
        self.on_text, self.on_error = on_text, on_error
        self.on_state = on_state or (lambda active: None)
        self._lock = threading.Lock()
        self._busy = False
        self._continuous = False
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
    @property
    def is_continuous(self): return self._continuous
    def pause_continuous(self):
        if self._continuous: self._pause_event.set()
    def resume_continuous(self):
        self._pause_event.clear()
    def listen_async(self):
        with self._lock:
            if self._busy: return False
            self._busy = True
        def worker():
            recognized = ""
            error_text = None
            try:
                recognized = listen_once(timeout_seconds=20)
            except Exception as exc:
                error_text = str(exc)
            finally:
                # Release the microphone lock before notifying the UI. The callback
                # may be queued on Tk's event loop and run immediately.
                with self._lock:
                    self._busy = False
            if recognized:
                self.on_text(recognized)
            elif error_text:
                self.on_error(error_text)
        threading.Thread(target=worker, daemon=True).start()
        return True
    def start_continuous(self):
        with self._lock:
            if self._busy: return False
            self._busy = True
            self._continuous = True
            self._stop_event.clear()
            self._pause_event.clear()
        def worker():
            try:
                _get_streaming_engine()
                self.on_state(True)
                while not self._stop_event.is_set():
                    while self._pause_event.is_set() and not self._stop_event.wait(0.1): pass
                    if self._stop_event.is_set(): break
                    try: text = listen_once(timeout_seconds=20, stop_event=self._stop_event)
                    except TimeoutError: continue
                    if text and not self._stop_event.is_set():
                        self.on_text(text)
            except Exception as exc: self.on_error(str(exc))
            finally:
                with self._lock:
                    self._continuous = False
                    self._busy = False
                self._pause_event.clear()
                self.on_state(False)
        threading.Thread(target=worker, daemon=True).start()
        return True
    def stop_continuous(self):
        if not self._continuous: return False
        self._stop_event.set()
        self._pause_event.clear()
        return True
