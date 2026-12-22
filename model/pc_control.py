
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
    original = message.strip()
    text = normalize_command(original)

    command_phrases = {
        "not defterini ac": "not defteri",
        "not defteri ac": "not defteri",
        "notepad ac": "not defteri",
        "hesap makinesini ac": "hesap makinesi",
        "hesap makinesi ac": "hesap makinesi",
        "calculator ac": "hesap makinesi",
        "dosya gezginini ac": "dosya gezgini",
        "dosya gezgini ac": "dosya gezgini",
        "explorer ac": "dosya gezgini",
        "paint ac": "paint",
        "gorev yoneticisini ac": "gorev yoneticisi",
        "gorev yoneticisi ac": "gorev yoneticisi",
        "task manager ac": "gorev yoneticisi",
        "denetim masasini ac": "denetim masasi",
        "denetim masasi ac": "denetim masasi",
        "ayarlari ac": "ayarlar",
        "windows ayarlarini ac": "ayarlar",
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
        (r"(?:google(?:'da| da)?|internette|webde)\s+ara\s+(.+)", "search_google"),
        (r"youtube(?:'da| da)?\s+ara\s+(.+)", "search_youtube"),
    ]

    for pattern, action_name in search_patterns:
        match = re.search(pattern, original, flags=re.IGNORECASE)
        if match:
            query = match.group(1).strip(" \t.!?")
            if query:
                return (action_name, query)

    site_match = re.search(
        r"(?:siteyi|web sitesini)\s+ac\s+([^\s]+)",
        original,
        flags=re.IGNORECASE
    )

    if site_match:
        address = site_match.group(1).strip(" \t.!?")

        if not address.startswith(("http://", "https://")):
            address = "https://" + address

        parsed = urlsplit(address)

        if parsed.scheme in ("http", "https") and parsed.hostname:
            if parsed.username is None and parsed.password is None:
                return ("open_url", address)

    return None


def describe_action(action):
    if isinstance(action, tuple):
        kind, value = action

        if kind == "open_folder":
            return f"{value.capitalize()} klasorunu acmam isteniyor."

        if kind == "search_google":
            return f"Google'da su aramayi yapmam isteniyor:\n{value}"

        if kind == "search_youtube":
            return f"YouTube'da su aramayi yapmam isteniyor:\n{value}"

        if kind == "open_url":
            return f"Su web sitesini acmam isteniyor:\n{value}"

    descriptions = {
        "not defteri": "Not Defteri uygulamasini acmam isteniyor.",
        "hesap makinesi": "Hesap Makinesi uygulamasini acmam isteniyor.",
        "dosya gezgini": "Dosya Gezgini'ni acmam isteniyor.",
        "paint": "Paint uygulamasini acmam isteniyor.",
        "gorev yoneticisi": "Gorev Yoneticisi'ni acmam isteniyor.",
        "denetim masasi": "Denetim Masasi'ni acmam isteniyor.",
        "ayarlar": "Windows Ayarlari'ni acmam isteniyor.",
    }

    return descriptions.get(action, f"{action} islemi isteniyor.")


def _open_folder(folder_key):
    folder_path = Path.home() / FOLDER_NAMES[folder_key]

    if not folder_path.exists():
        raise FileNotFoundError(f"Klasor bulunamadi: {folder_path}")

    if os.name == "nt":
        os.startfile(str(folder_path))
    else:
        webbrowser.open(folder_path.as_uri())


def run_action(action):
    if isinstance(action, tuple):
        kind, value = action

        if kind == "open_folder":
            _open_folder(value)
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

    command = APP_COMMANDS.get(action)

    if command is None:
        return "Bu komut desteklenmiyor."

    subprocess.Popen(command)
    return action.capitalize() + " acildi."
