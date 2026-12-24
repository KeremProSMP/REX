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


    def test_research_uses_snippets_when_pages_are_unavailable(self):
        fake_results = [{
            "title": "Test kaynağı",
            "url": "https://example.org/research",
            "snippet": "Bu örnek araştırma kaynağında bulunan açıklayıcı metindir."
        }]
        with patch("ai_services.get_api_key", return_value=""), patch(
            "web_search.search_web", return_value=fake_results
        ), patch("ai_services._extract_page", return_value=""):
            answer = __import__("ai_services").research_web("test araştırması")

        self.assertIn("Test kaynağı", answer)
        self.assertIn("https://example.org/research", answer)
        self.assertIn("API anahtarı eklenmedi", answer)

    def test_research_keeps_sources_when_ai_synthesis_fails(self):
        fake_results = [{
            "title": "Yedek kaynak",
            "url": "https://example.org/backup",
            "snippet": "Yedek kaynak açıklaması yeterince uzun olmasa da gösterilir."
        }]
        with patch("ai_services.get_api_key", return_value="sk_test_key"), patch(
            "web_search.search_web", return_value=fake_results
        ), patch("ai_services._extract_page", return_value=""), patch(
            "ai_services._chat_completion", side_effect=RuntimeError("test servis hatası")
        ):
            answer = __import__("ai_services").research_web("yedek kaynak testi")

        self.assertIn("Yedek kaynak", answer)
        self.assertIn("test servis hatası", answer)
        self.assertIn("https://example.org/backup", answer)

    def test_page_extractor_rejects_local_and_non_http_urls(self):
        services = __import__("ai_services")
        self.assertEqual(services._extract_page("file:///C:/secret.txt"), "")
        self.assertEqual(services._extract_page("http://localhost/private"), "")
        self.assertEqual(services._extract_page("http://printer.local/status"), "")
        self.assertFalse(services._is_safe_web_url("http://127.0.0.1/admin"))
        self.assertFalse(services._is_safe_web_url("http://10.0.0.8/private"))
        self.assertFalse(services._is_safe_web_url("http://[::1]/private"))
        self.assertTrue(services._is_safe_web_url("https://example.org/article"))

    def test_image_generation_requires_user_key(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch.dict(os.environ, {"APPDATA": temp}):
                set_api_key("")
                with self.assertRaisesRegex(RuntimeError, "API anahtar"):
                    generate_image("A beautiful mountain landscape")


if __name__ == "__main__":
    unittest.main()
