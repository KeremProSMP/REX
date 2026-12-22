import sys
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


if __name__ == "__main__":
    unittest.main()
