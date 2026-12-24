import unittest
from unittest.mock import patch

from web_search import search_web


class FakeDDGS:
    def __init__(self, timeout=15):
        self.timeout = timeout

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def text(self, query, region, safesearch, max_results):
        return [
            {"title": "İlk kaynak", "href": "https://example.org/one", "body": "İlk açıklama"},
            {"title": "Tekrar", "href": "https://example.org/one", "body": "Tekrar açıklama"},
            {"title": "Geçersiz", "href": "javascript:alert(1)", "body": "Atlanmalı"},
            {"title": "İkinci kaynak", "href": "https://example.net/two", "body": "İkinci açıklama"},
        ]


class WebSearchTests(unittest.TestCase):
    def test_search_normalizes_deduplicates_and_rejects_invalid_urls(self):
        with patch("web_search.DDGS", FakeDDGS):
            results = search_web("  REX araştırma  ", max_results=5)

        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["title"], "İlk kaynak")
        self.assertEqual(results[1]["url"], "https://example.net/two")

    def test_empty_query_does_not_call_provider(self):
        with patch("web_search.DDGS") as provider:
            self.assertEqual(search_web(" "), [])
        provider.assert_not_called()


if __name__ == "__main__":
    unittest.main()
