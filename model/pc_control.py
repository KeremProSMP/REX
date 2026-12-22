
import subprocess
import webbrowser


COMMANDS = {
    "not defteri": {
        "title": "Not Defteri",
        "command": ["notepad.exe"]
    },
    "hesap makinesi": {
        "title": "Hesap Makinesi",
        "command": ["calc.exe"]
    },
    "dosya gezgini": {
        "title": "Dosya Gezgini",
        "command": ["explorer.exe"]
    },
    "paint": {
        "title": "Paint",
        "command": ["mspaint.exe"]
    }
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

    if "google'da ara " in text:
        query = text.split("google'da ara ", 1)[1].strip()
        if query:
            return ("search", query)

    if "internette ara " in text:
        query = text.split("internette ara ", 1)[1].strip()
        if query:
            return ("search", query)

    return None


def run_action(action):
    if action == "not defteri":
        subprocess.Popen(COMMANDS[action]["command"])
        return "Not Defteri acildi."

    if action == "hesap makinesi":
        subprocess.Popen(COMMANDS[action]["command"])
        return "Hesap Makinesi acildi."

    if action == "dosya gezgini":
        subprocess.Popen(COMMANDS[action]["command"])
        return "Dosya Gezgini acildi."

    if action == "paint":
        subprocess.Popen(COMMANDS[action]["command"])
        return "Paint acildi."

    if isinstance(action, tuple) and action[0] == "search":
        query = action[1]
        url = "https://www.google.com/search?q=" + webbrowser.quote(query)
        webbrowser.open(url)
        return "Arama tarayicida acildi."

    return "Bu komut desteklenmiyor."
