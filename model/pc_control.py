
import os
import re
import subprocess
import unicodedata
import webbrowser
from pathlib import Path
from urllib.parse import quote, urlsplit


APP_COMMANDS = {
    "not defteri": ["notepad.exe"],
    "hesap makinesi": ["calc.exe"],
    "dosya gezgini": ["explorer.exe"],
    "paint": ["mspaint.exe"],
    "gorev yoneticisi": ["taskmgr.exe"],
    "denetim masasi": ["control.exe"],
}

FOLDER_NAMES = {
    "indirilenler": "Downloads",
    "masaustu": "Desktop",
    "belgeler": "Documents",
    "resimler": "Pictures",
    "videolar": "Videos",
}


def normalize_command(text):
    text = text.lower().replace("ı", "i")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(
        char for char in text
        if not unicodedata.combining(char)
    )
    text = text.replace("’", "'").replace("‘", "'")
    return re.sub(r"\s+", " ", text).strip()


def find_action(message):
    text = normalize_command(message)

    command_phrases = {
        "not defterini ac": "not defteri",
        "not defteri ac": "not defteri",
        "notepad ac": "not defteri",
        "not defterini baslat": "not defteri",
        "yazi yazma programini ac": "not defteri",

        "hesap makinesini ac": "hesap makinesi",
        "hesap makinesi ac": "hesap makinesi",
        "calculator ac": "hesap makinesi",
        "hesap makinesini baslat": "hesap makinesi",

        "dosya gezginini ac": "dosya gezgini",
        "dosya gezgini ac": "dosya gezgini",
        "explorer ac": "dosya gezgini",
        "dosyalarimi goster": "dosya gezgini",
        "dosyalarimi ac": "dosya gezgini",

        "paint ac": "paint",
        "resim cizme programini ac": "paint",

        "gorev yoneticisini ac": "gorev yoneticisi",
        "gorev yoneticisi ac": "gorev yoneticisi",
        "task manager ac": "gorev yoneticisi",
        "gorev yoneticisini goster": "gorev yoneticisi",

        "denetim masasini ac": "denetim masasi",
        "denetim masasi ac": "denetim masasi",

        "ayarlari ac": "ayarlar",
        "windows ayarlarini ac": "ayarlar",
        "google ac": "open_google",
        "google'i ac": "open_google",
        "youtube ac": "open_youtube",
        "youtube'u ac": "open_youtube",
        "tarayiciyi ac": "open_browser",
        "internet tarayicisini ac": "open_browser",
        "interneti ac": "open_browser",
        "web tarayicisini baslat": "open_browser",
        "bilgisayari kilitle": "lock_pc",
        "ekrani kilitle": "lock_pc",
        "oturumu kilitle": "lock_pc",
        "windowsu kilitle": "lock_pc",
    }

    for phrase in sorted(command_phrases, key=len, reverse=True):
        if phrase in text:
            return command_phrases[phrase]

    folder_phrases = {
        "indirilenleri ac": "indirilenler",
        "indirilenler klasorunu ac": "indirilenler",
        "downloads klasorunu ac": "indirilenler",

        "masaustunu ac": "masaustu",
        "masaustu klasorunu ac": "masaustu",

        "belgelerimi ac": "belgeler",
        "belgeleri ac": "belgeler",
        "belgeler klasorunu ac": "belgeler",

        "resimlerimi ac": "resimler",
        "resimler klasorunu ac": "resimler",

        "videolarimi ac": "videolar",
        "videolar klasorunu ac": "videolar",
    }

    for phrase in sorted(folder_phrases, key=len, reverse=True):
        if phrase in text:
            return ("open_folder", folder_phrases[phrase])

    search_patterns = [
        r"(?:google(?:'da| da)?|internette|webde)\s+(?:ara|arastir)\s+(.+)",
        r"google(?:'da| da)?\s+(.+?)\s+(?:ara|arastir)",
        r"youtube(?:'da| da)?\s+(.+?)\s+(?:ara|arastir)",
        r"youtube(?:'da| da)?\s+(?:ara|arastir)\s+(.+)",
        r"(?:internette|internetten|webde)\\s+(.+?)\\s+(?:bul|ara|arastir)",
    ]

    for index, pattern in enumerate(search_patterns):
        match = re.search(pattern, text)

        if match:
            query = match.group(1).strip(" .!?")

            if query:
                action = "search_youtube" if "youtube" in pattern else "search_google"
                return (action, query)

    site_match = re.search(
        r"(?:siteyi|web sitesini)\s+ac\s+([^\s]+)",
        text
    )

    if site_match:
        address = site_match.group(1).strip(" .!?")

        if not address.startswith(("http://", "https://")):
            address = "https://" + address

        parsed = urlsplit(address)

        if (
            parsed.scheme in ("http", "https")
            and parsed.hostname
            and parsed.username is None
            and parsed.password is None
        ):
            return ("open_url", address)

    return None


def describe_action(action):
    if isinstance(action, tuple):
        kind, value = action

        descriptions = {
            "open_folder": f"{value.capitalize()} klasorunu acmam isteniyor.",
            "search_google": f"Google'da su aramayi yapmam isteniyor:\n{value}",
            "search_youtube": f"YouTube'da su aramayi yapmam isteniyor:\n{value}",
            "open_url": f"Su web sitesini acmam isteniyor:\n{value}",
        }

        return descriptions.get(kind, "Bu islemi yapmam isteniyor.")

    descriptions = {
        "not defteri": "Not Defteri uygulamasini acmam isteniyor.",
        "hesap makinesi": "Hesap Makinesi uygulamasini acmam isteniyor.",
        "dosya gezgini": "Dosya Gezgini'ni acmam isteniyor.",
        "paint": "Paint uygulamasini acmam isteniyor.",
        "gorev yoneticisi": "Gorev Yoneticisi'ni acmam isteniyor.",
        "denetim masasi": "Denetim Masasi'ni acmam isteniyor.",
        "ayarlar": "Windows Ayarlari'ni acmam isteniyor.",
        "open_google": "Google ana sayfasini acmam isteniyor.",
        "open_youtube": "YouTube ana sayfasini acmam isteniyor.",
        "open_browser": "Varsayilan internet tarayicisini acmam isteniyor.",
        "lock_pc": "Windows oturumunu kilitlemem isteniyor.",
    }

    return descriptions.get(action, "Bu uygulamayi acmam isteniyor.")


def open_folder(folder_key):
    folder_path = Path.home() / FOLDER_NAMES[folder_key]

    if not folder_path.exists():
        raise FileNotFoundError(
            f"Klasor bulunamadi: {folder_path}"
        )

    if os.name == "nt":
        os.startfile(str(folder_path))
    else:
        webbrowser.open(folder_path.as_uri())


def run_action(action):
    if isinstance(action, tuple):
        kind, value = action

        if kind == "open_folder":
            open_folder(value)
            return f"{value.capitalize()} klasoru acildi."

        if kind == "search_google":
            webbrowser.open_new_tab(
                "https://www.google.com/search?q=" + quote(value)
            )
            return "Google aramasi tarayicida acildi."

        if kind == "search_youtube":
            webbrowser.open_new_tab(
                "https://www.youtube.com/results?search_query=" + quote(value)
            )
            return "YouTube aramasi tarayicida acildi."

        if kind == "open_url":
            webbrowser.open_new_tab(value)
            return "Web sitesi tarayicida acildi."

        return "Bu islem desteklenmiyor."

    if action == "ayarlar":
        if os.name != "nt":
            return "Windows Ayarlari yalnizca Windows'ta acilabilir."
        os.startfile("ms-settings:")
        return "Windows Ayarlari acildi."

    if action == "open_google":
        webbrowser.open_new_tab("https://www.google.com")
        return "Google acildi."

    if action == "open_youtube":
        webbrowser.open_new_tab("https://www.youtube.com")
        return "YouTube acildi."

    if action == "open_browser":
        webbrowser.open_new_tab("https://www.google.com")
        return "Varsayilan tarayici acildi."

    if action == "lock_pc":
        if os.name != "nt":
            return "Ekran kilitleme yalnizca Windows'ta destekleniyor."
        import ctypes
        ctypes.windll.user32.LockWorkStation()
        return "Windows oturumu kilitlendi."

    command = APP_COMMANDS.get(action)

    if command is None:
        return "Bu komut desteklenmiyor."

    subprocess.Popen(command)
    return action.capitalize() + " acildi."
