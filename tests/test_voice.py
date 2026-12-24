import sys
import threading
import time
import unittest
from unittest.mock import patch

import voice


class VoiceConsoleStreamTests(unittest.TestCase):
    def test_windowed_app_gets_writable_stdout_and_stderr(self):
        original_stdout = sys.stdout
        original_stderr = sys.stderr
        created_before = len(voice._null_streams)
        try:
            with patch.object(voice.sys, "stdout", None), patch.object(voice.sys, "stderr", None):
                voice._ensure_console_streams()
                self.assertIsNotNone(sys.stdout)
                self.assertIsNotNone(sys.stderr)
                sys.stdout.write("")
                sys.stderr.write("")
        finally:
            sys.stdout = original_stdout
            sys.stderr = original_stderr
            for stream in voice._null_streams[created_before:]:
                try:
                    stream.close()
                except Exception:
                    pass
            del voice._null_streams[created_before:]


class VoiceAssistantTests(unittest.TestCase):
    def test_one_shot_listening_delivers_recognized_text(self):
        received = []
        errors = []
        finished = threading.Event()

        def on_text(value):
            received.append(value)
            finished.set()

        def on_error(value):
            errors.append(value)
            finished.set()

        assistant = voice.VoiceAssistant(on_text, on_error)
        original_on_text = on_text

        def on_text_after_release(value):
            self.assertFalse(assistant._busy)
            original_on_text(value)

        assistant.on_text = on_text_after_release
        with patch.object(voice, "listen_once", return_value="Merhaba REX"):
            self.assertTrue(assistant.listen_async())
            self.assertTrue(finished.wait(2))

        self.assertEqual(received, ["Merhaba REX"])
        self.assertEqual(errors, [])
        self.assertFalse(assistant._busy)


    def test_one_shot_error_callback_runs_after_microphone_release(self):
        assistant_holder = {}
        errors = []
        finished = threading.Event()

        def on_error(message):
            self.assertFalse(assistant_holder["assistant"]._busy)
            errors.append(message)
            finished.set()

        assistant = voice.VoiceAssistant(lambda _: None, on_error)
        assistant_holder["assistant"] = assistant
        with patch.object(voice, "listen_once", side_effect=RuntimeError("mikrofon test hatası")):
            self.assertTrue(assistant.listen_async())
            self.assertTrue(finished.wait(2))

        self.assertEqual(errors, ["mikrofon test hatası"])

    def test_one_shot_rejects_parallel_microphone_session(self):
        entered = threading.Event()
        release = threading.Event()

        def slow_listen(**kwargs):
            entered.set()
            release.wait(2)
            return "tamam"

        assistant = voice.VoiceAssistant(lambda _: None, lambda _: None)
        with patch.object(voice, "listen_once", side_effect=slow_listen):
            self.assertTrue(assistant.listen_async())
            self.assertTrue(entered.wait(2))
            self.assertFalse(assistant.listen_async())
            release.set()
            deadline = time.monotonic() + 2
            while assistant._busy and time.monotonic() < deadline:
                time.sleep(0.01)

        self.assertFalse(assistant._busy)

    def test_continuous_listening_stops_cleanly(self):
        entered = threading.Event()
        stopped = threading.Event()
        states = []

        def blocked_listen(timeout_seconds=20, stop_event=None, **kwargs):
            entered.set()
            stop_event.wait(2)
            return ""

        def on_state(active):
            states.append(active)
            if not active:
                stopped.set()

        assistant = voice.VoiceAssistant(lambda _: None, lambda error: self.fail(error), on_state)
        with patch.object(voice, "_get_streaming_engine"), patch.object(
            voice, "listen_once", side_effect=blocked_listen
        ):
            self.assertTrue(assistant.start_continuous())
            self.assertTrue(entered.wait(2))
            self.assertTrue(assistant.is_continuous)
            self.assertTrue(assistant.stop_continuous())
            self.assertTrue(stopped.wait(2))

        self.assertEqual(states, [True, False])
        self.assertFalse(assistant.is_continuous)
        self.assertFalse(assistant._busy)

    def test_dependency_check_reports_missing_speech_recognition_packages(self):
        real_import = __import__

        def fake_import(name, *args, **kwargs):
            if name == "mihu_stt":
                raise ImportError(name)
            return real_import(name, *args, **kwargs)

        with patch("builtins.__import__", side_effect=fake_import):
            missing = voice.check_voice_dependencies()

        self.assertIn("mihu_stt", missing)
        self.assertNotIn("sounddevice", missing)
        self.assertNotIn("pyttsx3", missing)

    def test_tts_dependency_is_checked_separately(self):
        with patch("builtins.__import__", side_effect=ImportError("pyttsx3")):
            missing = voice.check_tts_dependencies()
        self.assertEqual(missing, ["pyttsx3"])


if __name__ == "__main__":
    unittest.main()
