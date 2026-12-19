
import sys
import threading
from pathlib import Path
import tkinter as tk
from tkinter import scrolledtext, messagebox

import torch

from chat import REXTransformer


def resource_path(relative):
    if getattr(sys, "frozen", False):
        base = Path(sys._MEIPASS)
    else:
        base = Path(__file__).resolve().parent.parent
    return base / relative


MODEL_FILE = resource_path("artifacts/rex-tiny-transformer.pt")
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


class REXDesktop:
    def __init__(self, root):
        self.root = root
        self.root.title("REX AI")
        self.root.geometry("850x650")
        self.root.minsize(600, 450)
        self.root.configure(bg="#0b0e14")

        self.model = None
        self.stoi = {}
        self.itos = {}
        self.ready = False

        self.build_ui()
        self.write_message("REX", "REX başlatılıyor...")

        threading.Thread(
            target=self.load_model,
            daemon=True
        ).start()

    def build_ui(self):
        header = tk.Frame(self.root, bg="#121722", height=75)
        header.pack(fill="x")

        tk.Label(
            header,
            text="REX",
            font=("Segoe UI", 23, "bold"),
            fg="#e53945",
            bg="#121722"
        ).pack(side="left", padx=22, pady=15)

        self.status = tk.Label(
            header,
            text="Model yükleniyor...",
            font=("Segoe UI", 10),
            fg="#aaaaaa",
            bg="#121722"
        )
        self.status.pack(side="right", padx=20)

        self.chat = scrolledtext.ScrolledText(
            self.root,
            bg="#0b0e14",
            fg="#eeeeee",
            insertbackground="white",
            font=("Segoe UI", 11),
            wrap=tk.WORD,
            relief="flat",
            padx=18,
            pady=18,
            state="disabled"
        )
        self.chat.pack(fill="both", expand=True, padx=15, pady=15)

        bottom = tk.Frame(self.root, bg="#121722")
        bottom.pack(fill="x", padx=15, pady=(0, 15))

        self.entry = tk.Entry(
            bottom,
            bg="#202735",
            fg="white",
            insertbackground="white",
            font=("Segoe UI", 12),
            relief="flat"
        )
        self.entry.pack(
            side="left",
            fill="x",
            expand=True,
            padx=12,
            pady=13,
            ipady=10
        )
        self.entry.bind("<Return>", self.send_message)

        self.send_button = tk.Button(
            bottom,
            text="Gönder",
            command=self.send_message,
            bg="#e53945",
            fg="white",
            activebackground="#bd2632",
            activeforeground="white",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padx=20,
            pady=12,
            cursor="hand2"
        )
        self.send_button.pack(side="right", padx=12)

        self.entry.focus_set()

    def write_message(self, sender, message):
        self.chat.configure(state="normal")
        self.chat.insert(tk.END, f"\n{sender}\n", "sender")
        self.chat.insert(tk.END, message + "\n")
        self.chat.tag_config(
            "sender",
            foreground="#e53945",
            font=("Segoe UI", 11, "bold")
        )
        self.chat.see(tk.END)
        self.chat.configure(state="disabled")

    def load_model(self):
        try:
            if not MODEL_FILE.exists():
                raise FileNotFoundError(
                    f"Model bulunamadı:\n{MODEL_FILE}"
                )

            checkpoint = torch.load(
                MODEL_FILE,
                map_location=DEVICE,
                weights_only=True
            )

            self.stoi = checkpoint["stoi"]
            self.itos = {
                int(k): v
                for k, v in checkpoint["itos"].items()
            }

            self.model = REXTransformer(
                checkpoint["vocab_size"]
            ).to(DEVICE)

            self.model.load_state_dict(
                checkpoint["model_state_dict"]
            )
            self.model.eval()

            self.ready = True

            self.root.after(
                0,
                lambda: self.status.config(
                    text=f"REX hazır • {DEVICE.upper()}",
                    fg="#55dd88"
                )
            )
            self.root.after(
                0,
                lambda: self.write_message(
                    "REX",
                    "Merhaba! Ben REX. Artık sohbet edebiliriz."
                )
            )

        except Exception as error:
            self.root.after(
                0,
                lambda: self.status.config(
                    text="Model yüklenemedi",
                    fg="#ff5555"
                )
            )
            self.root.after(
                0,
                lambda: messagebox.showerror(
                    "REX Hatası",
                    str(error)
                )
            )

    def send_message(self, event=None):
        prompt = self.entry.get().strip()

        if not prompt:
            return

        if not self.ready:
            self.write_message(
                "REX",
                "Model henüz hazır değil. Biraz bekle."
            )
            return

        self.entry.delete(0, tk.END)
        self.write_message("Sen", prompt)

        self.send_button.config(state="disabled")
        self.status.config(text="REX düşünüyor...")

        threading.Thread(
            target=self.generate_answer,
            args=(prompt,),
            daemon=True
        ).start()

    def generate_answer(self, prompt):
        try:
            tokens = [
                self.stoi[c]
                for c in prompt
                if c in self.stoi
            ]

            if not tokens:
                answer = "Bu karakterleri henüz bilmiyorum."
            else:
                context = torch.tensor(
                    [tokens],
                    dtype=torch.long,
                    device=DEVICE
                )

                with torch.no_grad():
                    output = self.model.generate(
                        context,
                        max_new_tokens=150
                    )[0]

                answer = "".join(
                    self.itos[int(i)]
                    for i in output[len(tokens):].cpu()
                )

                if not answer.strip():
                    answer = "Henüz cevap üretemedim."

        except Exception as error:
            answer = f"Bir hata oluştu: {error}"

        self.root.after(
            0,
            lambda: self.finish_answer(answer)
        )

    def finish_answer(self, answer):
        self.write_message("REX", answer)
        self.send_button.config(state="normal")
        self.status.config(
            text=f"REX hazır • {DEVICE.upper()}",
            fg="#55dd88"
        )
        self.entry.focus_set()


def main():
    root = tk.Tk()
    REXDesktop(root)
    root.mainloop()


if __name__ == "__main__":
    main()
