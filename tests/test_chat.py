import unittest

from chat import find_knowledge_answer, generate_answer, normalize_text


class ChatFallbackTests(unittest.TestCase):
    def setUp(self):
        self.knowledge = [
            ("Python nedir?", "Python bir programlama dili."),
            ("Minecraft nedir?", "Minecraft bir sandbox oyunudur."),
        ]

    def test_known_question_uses_knowledge_base(self):
        answer = generate_answer(self.knowledge, {}, {}, "Python nedir?")
        self.assertEqual(answer, "Python bir programlama dili.")

    def test_unknown_question_is_marked_for_web_search(self):
        answer = generate_answer(self.knowledge, {}, {}, "Mars'ta su var mı?")
        self.assertIn("internetten arastiriyorum", answer.lower())

    def test_turkish_dotted_and_dotless_i_normalization(self):
        self.assertEqual(normalize_text("İSTANBUL IĞDIR"), "istanbul igdir")

    def test_unmatched_question_does_not_get_random_knowledge(self):
        self.assertIsNone(find_knowledge_answer(self.knowledge, "Jüpiter'in uyduları"))


if __name__ == "__main__":
    unittest.main()
