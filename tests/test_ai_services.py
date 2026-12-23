import os
import tempfile
import unittest
from unittest.mock import patch

from ai_services import get_api_key, set_api_key, generate_image


class AIServiceSettingsTests(unittest.TestCase):
    def test_api_key_is_saved_only_in_user_appdata(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch.dict(os.environ, {"APPDATA": temp}):
                set_api_key("sk_test_REX_KEY")
                self.assertEqual(get_api_key(), "sk_test_REX_KEY")
                set_api_key("")
                self.assertEqual(get_api_key(), "")

    def test_rejects_non_secret_key(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch.dict(os.environ, {"APPDATA": temp}):
                with self.assertRaises(ValueError):
                    set_api_key("not-a-secret-key")

    def test_image_generation_requires_user_key(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch.dict(os.environ, {"APPDATA": temp}):
                set_api_key("")
                with self.assertRaisesRegex(RuntimeError, "API anahtar"):
                    generate_image("A beautiful mountain landscape")


if __name__ == "__main__":
    unittest.main()
