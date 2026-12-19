
import sys
import threading
from pathlib import Path
import tkinter as tk
from tkinter import scrolledtext, messagebox

import torch

# Paketlenmiş uygulamada dosyaların konumunu bul.
def resource_path(relative_path):
    if getattr(sys, "frozen", False):
        base = Path(sys._MEIPASS)
    else:
        base = Path(__file__).resolve().parent.parent

    return base / relative_path


# chat.py içindeki eğitim modeli mimarisini kullan.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from chat import REXTransformer

MODEL_FILE = resource_path("artifacts/rex-tiny-transformer.pt")
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

model = None
stoi = {}
itos = {}


def load_model():
    global model, stoi, itos

    if not MODEL_FILE.exists():
        raise FileNotFoundError(
            "REX modeli bulunamadi:\n" + str(MODEL_FILE)
        )

    checkpoint = torch.load(
        MODEL_FILE,
        map_location=DEVICE,
        weights_only=True
    )

    stoi = checkpoint["stoi"]
    itos = {
        int(k): v for k, v in checkpoint["itos"].items()
    }

    model = REXTransformer(checkpoint["vocab_size"]).to(DEVICE)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()


def add_message(sender, message):
    chat_box.configure(state="normal")
    chat_box.insert(tk.END, f"{sender}: {message}\n\n")
    chat_box.see(tk.END)
    chat_box.configure(state="disabled")


def generate_reply(prompt):
    try:
        tokens = [stoi[c] for c in prompt if c in stoi]

        if not tokens:
            root.after(
                0,
                lambda: add_message(
                    "REX",
                    "Bu karakterleri henuz bilmiyorum."
                )
            )
            return

        context = torch.tensor(
            [tokens],
            dtype=torch.long,
            device=DEVICE
        )

        with torch.no_grad():
            output = model.generate(
                context,
                max_new_tokens=120
            )[0]

        answer = "".join(
            itos[int(i)]
            for i in output[len(tokens):].cpu()
        )

        root.after(
            0,
            lambda: add_message("REX", answer)
        )

    except Exception as error:
        root.after(
            0,
            lambda: add_message("HATA", str(error))
        )

    finally:
        root.after(0, enable_send)


def enable_send():
    send_button.configure(state="normal")
    message_entry.configure(state="normal")
    message_entry.focus()


def send_message(event=None):
    prompt = message_entry.get().strip()

    if not prompt:
        return

    message_entry.delete(0, tk.END)
    add_message("Sen", prompt)

    send_button.configure(state="disabled")
    message_entry.configure(state="disabled")

    threading.Thread(
        target=generate_reply,
        args=(prompt,),
        daemon=True
    ).start()


def main():
    global root, chat_box, message_entry, send_button

    root = tk.Tk()
    root.title("REX AI")
    root.geometry("900x650")
    root.minsize(650, 450)
    root.configure(bg="#10131c")

    header = tk.Frame(root, bg="#171d2b", height=75)
    header.pack(fill="x")
    header.pack_propagate(False)

    tk.Label(
        header,
        text="REX AI",
        font=("Segoe UI", 23, "bold"),
        fg="#ffffff",
        bg="#171d2b"
    ).pack(side="left", padx=25, pady=15)

    tk.Label(
        header,
        text="Kendi egitilmis yapay zeka modelin",
        font=("Segoe UI", 10),
        fg="#aab5cc",
        bg="#171d2b"
    ).pack(side="right", padx=20)

    chat_box = scrolledtext.ScrolledText(
        root,
        font=("Segoe UI", 12),
        bg="#171d2b",
        fg="#ffffff",
        insertbackground="white",
        wrap=tk.WORD,
        padx=15,
        pady=15,
        relief="flat",
        state="disabled"
    )
    chat_box.pack(fill="both", expand=True, padx=18, pady=18)

    bottom = tk.Frame(root, bg="#10131c")
    bottom.pack(fill="x", padx=18, pady=(0, 18))

    message_entry = tk.Entry(
        bottom,
        font=("Segoe UI", 13),
        bg="#222a3b",
        fg="white",
        insertbackground="white",
        relief="flat"
    )
    message_entry.pack(
        side="left",
        fill="x",
        expand=True,
        ipady=14,
        padx=(0, 10)
    )

    message_entry.bind("<Return>", send_message)

    send_button = tk.Button(
        bottom,
        text="GONDER",
        font=("Segoe UI", 11, "bold"),
        bg="#e5253a",
        fg="white",
        activebackground="#bd1d30",
        activeforeground="white",
        relief="flat",
        padx=22,
        pady=12,
        command=send_message
    )
    send_button.pack(side="right")

    add_message("REX", "Merhaba! Ben REX. Sohbete hazirim.")

    try:
        load_model()
        root.title("REX AI - Hazir")
    except Exception as error:
        messagebox.showerror("REX Model Hatasi", str(error))
        root.destroy()
        return

    message_entry.focus()
    root.mainloop()


if __name__ == "__main__":
    main()
