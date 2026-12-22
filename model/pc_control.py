
import subprocess
import webbrowser
from urllib.parse import quote


COMMANDS = {
    "not defteri": ["notepad.exe"],
    "hesap makinesi": ["calc.exe"],
    "dosya gezgini": ["explorer.exe"],
    "paint": ["mspaint.exe"]
}


def find_action(message):
    text = message.lower().strip()

    phrases = {
        "not defterini aç": "not defteri",
        "not defteri aç": "not defteri",
        "hesap makinesini aç": "hesap makinesi",
        "hesap makinesi aç": "hesap makinesi",
        "dosya gezginini aç": "dosya gezgini",
        "dosya gezgini aç": "dosya gezgini",
        "paint aç": "paint"
    }

    for phrase, action in phrases.items():
        if phrase in text:
            return action

    for phrase in ("google'da ara ", "internette ara "):
        if phrase in text:
            query = text.split(phrase, 1)[1].strip()
            if query:
                return ("search", query)

    return None


def run_action(action):
    if isinstance(action, tuple) and action[0] == "search":
        query = quote(action[1])
        webbrowser.open("https://www.google.com/search?q=" + query)
        return "Arama tarayicida acildi."

    if action not in COMMANDS:
        return "Bu komut desteklenmiyor."

    subprocess.Popen(COMMANDS[action])
    return action.capitalize() + " acildi."
