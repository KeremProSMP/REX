import unittest

from pc_control import find_action, describe_action


class PCControlTests(unittest.TestCase):
    def test_open_apps(self):
        self.assertEqual(find_action("Not defterini aç"), "not defteri")
        self.assertEqual(find_action("Hesap makinesini aç"), "hesap makinesi")
        self.assertEqual(find_action("Görev yöneticisini aç"), "gorev yoneticisi")
        self.assertEqual(find_action("Yazı yazma programını aç"), "not defteri")
        self.assertEqual(find_action("İnterneti aç"), "open_browser")
        self.assertEqual(find_action("Oturumu kilitle"), "lock_pc")

    def test_open_folders(self):
        self.assertEqual(find_action("İndirilenler klasörünü aç"), ("open_folder", "indirilenler"))
        self.assertEqual(find_action("Masaüstünü aç"), ("open_folder", "masaustu"))

    def test_web_commands(self):
        self.assertEqual(find_action("Google aç"), "open_google")
        self.assertEqual(find_action("YouTube aç"), "open_youtube")
        self.assertEqual(find_action("Google'da Minecraft ara"), ("search_google", "minecraft"))
        self.assertEqual(find_action("İnternetten uçak simülatörü bul"), ("search_google", "uçak simülatörü"))

    def test_lock_requires_confirmation_description(self):
        action = find_action("Bilgisayarı kilitle")
        self.assertEqual(action, "lock_pc")
        self.assertIn("kilitle", describe_action(action).lower())

    def test_unknown_command_is_not_executed(self):
        self.assertIsNone(find_action("Bütün dosyaları sil"))


if __name__ == "__main__":
    unittest.main()
