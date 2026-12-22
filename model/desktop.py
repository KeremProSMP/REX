import threading
import tkinter as tk
from tkinter import scrolledtext, messagebox

from chat import load_rex, generate_answer
from pc_control import find_action, run_action, describe_action
from voice import VoiceAssistant, speak_async

knowledge = None
stoi = {}
itos = {}
root = None
chat_box = None
message_entry = None
send_button = None
voice_button = None
continuous_button = None
voice_assistant = None


def add_message(sender, message):
    chat_box.configure(state="normal")
    chat_box.insert(tk.END, f"{sender}: {message}\n\n")
    chat_box.see(tk.END)
    chat_box.configure(state="disabled")


def enable_send():
    if root is None or not root.winfo_exists():
        return
    send_button.configure(state="normal")
    message_entry.configure(state="normal")
    voice_button.configure(state="normal", text="MIKROFON")
    message_entry.focus()


def update_continuous_state(active):
    def update():
        if root is None or not root.winfo_exists():
            return
        if active:
            continuous_button.configure(text="DINLEMEYI DURDUR", bg="#b3263b")
        else:
            continuous_button.configure(text="SUREKLI DINLE", bg="#286b59")
    root.after(0, update)


def toggle_continuous_listening():
    if voice_assistant.is_continuous:
        voice_assistant.stop_continuous()
        add_message("REX", "Surekli dinleme durduruluyor.")
        return
    if not voice_assistant.start_continuous():
        add_message("REX", "Mikrofon su anda baska bir islemde.")


def execute_pc_action(action):
    try:
        result = run_action(action)
        add_message("REX", result)
        speak_async(result)
    except Exception as error:
        add_message("HATA", str(error))
    finally:
        enable_send()


def request_pc_permission(action):
    approved = messagebox.askyesno(
        "REX - Islem Onayi",
        describe_action(action)
        + "\n\nBu islemi gerceklestirmeme izin veriyor musun?"
    )
    if approved:
        execute_pc_action(action)
    else:
        message = "Islem iptal edildi. Izinsiz islem yapmam."
        add_message("REX", message)
        speak_async(message)
        enable_send()


def show_answer(answer):
    add_message("REX", answer)
    speak_async(answer)
    enable_send()


def show_error(error_text):
    add_message("HATA", error_text)
    enable_send()


def generate_reply(prompt):
    try:
        action = find_action(prompt)
        if action is not None:
            root.after(0, lambda selected=action: request_pc_permission(selected))
            return
        answer = generate_answer(knowledge, stoi, itos, prompt)
        root.after(0, lambda result=answer: show_answer(result))
    except Exception as error:
        root.after(0, lambda result=str(error): show_error(result))


def send_message(event=None):
    prompt = message_entry.get().strip()
    if not prompt:
        return
    message_entry.delete(0, tk.END)
    add_message("Sen", prompt)
    send_button.configure(state="disabled")
    voice_button.configure(state="disabled")
    message_entry.configure(state="disabled")
    threading.Thread(target=generate_reply, args=(prompt,), daemon=True).start()


def voice_text_received(text):
    def deliver():
        if not root.winfo_exists():
            return
        add_message("Mikrofon", text)
        message_entry.delete(0, tk.END)
        message_entry.insert(0, text)
        enable_send()
        send_message()
    root.after(0, deliver)


def voice_error_received(error_text):
    def deliver():
        if not root.winfo_exists():
            return
        add_message("SES HATASI", error_text)
        enable_send()
    root.after(0, deliver)


def start_voice_command():
    voice_button.configure(state="disabled", text="DINLENIYOR...")
    send_button.configure(state="disabled")
    message_entry.configure(state="disabled")
    if not voice_assistant.listen_async():
        add_message("REX", "Zaten mikrofonu dinliyorum.")
        enable_send()


def main():
    global root, chat_box, message_entry, send_button
    global voice_button, continuous_button, voice_assistant, knowledge, stoi, itos

    root = tk.Tk()
    root.title("REX AI 2.5")
    root.geometry("1000x720")
    root.minsize(700, 520)
    root.configure(bg="#10131c")
    root.grid_columnconfigure(0, weight=1)
    root.grid_rowconfigure(1, weight=1)

    header = tk.Frame(root, bg="#171d2b", height=78)
    header.grid(row=0, column=0, sticky="ew")
    header.grid_propagate(False)

    tk.Label(
        header, text="REX AI", font=("Segoe UI", 23, "bold"),
        fg="white", bg="#171d2b"
    ).pack(side="left", padx=25, pady=13)

    tk.Label(
        header, text="REX 2.5 | Cevrimdisi ses + onayli bilgisayar kontrolu",
        font=("Segoe UI", 10), fg="#aab5cc", bg="#171d2b"
    ).pack(side="right", padx=20)

    chat_box = scrolledtext.ScrolledText(
        root, font=("Segoe UI", 12), bg="#171d2b", fg="white",
        insertbackground="white", wrap=tk.WORD, padx=15, pady=15,
        relief="flat", state="disabled"
    )
    chat_box.grid(row=1, column=0, sticky="nsew", padx=18, pady=(15, 8))

    bottom = tk.Frame(root, bg="#20283a", padx=12, pady=12)
    bottom.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 18))
    bottom.grid_columnconfigure(1, weight=1)

    tk.Label(
        bottom, text="MESAJIN:", font=("Segoe UI", 10, "bold"),
        fg="#aab5cc", bg="#20283a"
    ).grid(row=0, column=0, padx=(0, 10), pady=4)

    message_entry = tk.Entry(
        bottom, font=("Segoe UI", 13), bg="white", fg="#10131c",
        insertbackground="#10131c", relief="flat"
    )
    message_entry.grid(row=0, column=1, sticky="ew", ipady=12, padx=(0, 10))
    message_entry.bind("<Return>", send_message)

    voice_button = tk.Button(
        bottom, text="MIKROFON", font=("Segoe UI", 10, "bold"),
        bg="#286b9b", fg="white", activebackground="#1e5278",
        activeforeground="white", relief="flat", padx=12, pady=11,
        command=start_voice_command
    )
    voice_button.grid(row=0, column=2, padx=(0, 8))

    continuous_button = tk.Button(
        bottom, text="SUREKLI DINLE", font=("Segoe UI", 9, "bold"),
        bg="#286b59", fg="white", activebackground="#1d4e41",
        activeforeground="white", relief="flat", padx=10, pady=11,
        command=toggle_continuous_listening
    )
    continuous_button.grid(row=0, column=3, padx=(0, 8))

    send_button = tk.Button(
        bottom, text="GONDER", font=("Segoe UI", 11, "bold"),
        bg="#e5253a", fg="white", activebackground="#bd1d30",
        activeforeground="white", relief="flat", padx=20, pady=11,
        command=send_message
    )
    send_button.grid(row=0, column=4)

    add_message(
        "REX",
        "Merhaba! Ben REX 2.5. Yazabilir veya MIKROFON dugmesine "
        "basarak Turkce komut verebilirsin. PC islemleri icin her "
        "zaman once senden onay isterim. Tek komut icin MIKROFON, "
        "surekli dinleme icin SUREKLI DINLE dugmesini kullan. Ornek: "
        "Not defterini ac."
    )

    try:
        knowledge, stoi, itos = load_rex()
        voice_assistant = VoiceAssistant(
            voice_text_received, voice_error_received, update_continuous_state
        )
        root.title("REX AI 2.5 - Hazir")
    except Exception as error:
        messagebox.showerror("REX Baslatma Hatasi", str(error))
        root.destroy()
        return

    message_entry.focus()
    root.mainloop()


if __name__ == "__main__":
    main()
