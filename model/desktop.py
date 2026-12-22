
import threading
import tkinter as tk
from tkinter import scrolledtext, messagebox

from chat import load_rex, generate_answer
from pc_control import find_action, run_action, describe_action

knowledge = None
stoi = {}
itos = {}

root = None
chat_box = None
message_entry = None
send_button = None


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
    message_entry.focus()


def execute_pc_action(action):
    try:
        add_message("REX", run_action(action))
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
        add_message("REX", "Islem iptal edildi. Izinsiz islem yapmam.")
        enable_send()


def show_answer(answer):
    add_message("REX", answer)
    enable_send()


def show_error(error_text):
    add_message("HATA", error_text)
    enable_send()


def generate_reply(prompt):
    try:
        action = find_action(prompt)

        if action is not None:
            root.after(
                0,
                lambda selected=action: request_pc_permission(selected)
            )
            return

        answer = generate_answer(knowledge, stoi, itos, prompt)

        root.after(
            0,
            lambda result=answer: show_answer(result)
        )

    except Exception as error:
        root.after(
            0,
            lambda result=str(error): show_error(result)
        )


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
    global knowledge, stoi, itos

    root = tk.Tk()
    root.title("REX AI 2.3")
    root.geometry("950x700")
    root.minsize(650, 500)
    root.configure(bg="#10131c")

    root.grid_columnconfigure(0, weight=1)
    root.grid_rowconfigure(1, weight=1)

    header = tk.Frame(root, bg="#171d2b", height=78)
    header.grid(row=0, column=0, sticky="ew")
    header.grid_propagate(False)

    tk.Label(
        header,
        text="REX AI",
        font=("Segoe UI", 23, "bold"),
        fg="white",
        bg="#171d2b"
    ).pack(side="left", padx=25, pady=13)

    tk.Label(
        header,
        text="REX 2.3 | Turkce bilgi asistani + PC kontrol",
        font=("Segoe UI", 10),
        fg="#aab5cc",
        bg="#171d2b"
    ).pack(side="right", padx=20)

    chat_box = scrolledtext.ScrolledText(
        root,
        font=("Segoe UI", 12),
        bg="#171d2b",
        fg="white",
        insertbackground="white",
        wrap=tk.WORD,
        padx=15,
        pady=15,
        relief="flat",
        state="disabled"
    )

    chat_box.grid(
        row=1,
        column=0,
        sticky="nsew",
        padx=18,
        pady=(15, 8)
    )

    bottom = tk.Frame(root, bg="#20283a", padx=12, pady=12)
    bottom.grid(
        row=2,
        column=0,
        sticky="ew",
        padx=18,
        pady=(0, 18)
    )

    bottom.grid_columnconfigure(1, weight=1)

    tk.Label(
        bottom,
        text="MESAJIN:",
        font=("Segoe UI", 10, "bold"),
        fg="#aab5cc",
        bg="#20283a"
    ).grid(row=0, column=0, padx=(0, 10), pady=4)

    message_entry = tk.Entry(
        bottom,
        font=("Segoe UI", 13),
        bg="white",
        fg="#10131c",
        insertbackground="#10131c",
        relief="flat"
    )

    message_entry.grid(
        row=0,
        column=1,
        sticky="ew",
        ipady=12,
        padx=(0, 10)
    )

    message_entry.bind("<Return>", send_message)

    send_button = tk.Button(
        bottom,
        text="MESAJ GONDER",
        font=("Segoe UI", 11, "bold"),
        bg="#e5253a",
        fg="white",
        activebackground="#bd1d30",
        activeforeground="white",
        relief="flat",
        padx=20,
        pady=11,
        command=send_message
    )

    send_button.grid(row=0, column=2)

    add_message(
        "REX",
        "Merhaba! Ben REX 2.3. Sorularini bilgi dosyamdan "
        "eslestirerek cevaplarim. Emin olmadigimda bunu soylerim.\n"
        "Ornek: Python nedir? / Arduino nedir? / Not defterini ac."
    )

    try:
        knowledge, stoi, itos = load_rex()
        root.title("REX AI 2.3 - Hazir")

    except Exception as error:
        messagebox.showerror("REX Baslatma Hatasi", str(error))
        root.destroy()
        return

    message_entry.focus()
    root.mainloop()


if __name__ == "__main__":
    main()
