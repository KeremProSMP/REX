"""REX AI 3.3 - desktop assistant with Jarvis and web research."""
import threading
import tkinter as tk
from tkinter import scrolledtext, messagebox, simpledialog
from chat import load_rex, generate_answer, app_root
from pc_control import find_action, run_action, describe_action
from voice import VoiceAssistant, speak_async
from web_search import search_web
from ai_services import chat_with_ai, research_web, generate_image, get_api_key, set_api_key

BG = "#0b1020"
SIDEBAR = "#10182b"
PANEL = "#151f35"
PANEL_2 = "#1b2943"
TEXT = "#f4f7ff"
MUTED = "#9aa9c4"
RED = "#ef4056"
BLUE = "#3978c8"
GREEN = "#269b78"

knowledge = None
stoi = {}
itos = {}
root = None
chat_box = message_entry = send_button = voice_button = continuous_button = None
voice_assistant = None
page_host = sidebar = status_label = None
research_entry = research_status = research_output = research_button = None
current_page = "Sohbet"
jarvis_mode = False
jarvis_mode_button = None
nav_buttons = {}
busy = False
message_history = []


def _render_message(sender, message):
    if current_page not in ("Sohbet", "Jarvis") or chat_box is None:
        return
    try:
        if not chat_box.winfo_exists():
            return
    except tk.TclError:
        return
    if chat_box is None or not chat_box.winfo_exists():
        return
    chat_box.configure(state="normal")
    if sender == "Sen":
        tag = "user"
    elif sender == "HATA" or sender == "SES HATASI":
        tag = "error"
    else:
        tag = "rex"
    chat_box.insert(tk.END, f"{sender}\n", tag + "_name")
    chat_box.insert(tk.END, f"{message}\n\n", tag)
    chat_box.see(tk.END)
    chat_box.configure(state="disabled")


def add_message(sender, message):
    message_history.append((sender, message))
    _render_message(sender, message)


def set_status(text, color=MUTED):
    if status_label is not None and status_label.winfo_exists():
        status_label.configure(text=text, fg=color)


def sync_voice_controls():
    """Keep recreated chat/Jarvis controls in sync with real worker state."""
    if root is None or not root.winfo_exists():
        return
    assistant = voice_assistant
    continuous = bool(assistant and assistant.is_continuous)
    one_shot_busy = bool(assistant and assistant._busy and not continuous)
    blocked = busy or one_shot_busy

    if send_button is not None and send_button.winfo_exists():
        send_button.configure(state="disabled" if blocked else "normal")
    if message_entry is not None and message_entry.winfo_exists():
        message_entry.configure(state="disabled" if blocked else "normal")
    if voice_button is not None and voice_button.winfo_exists():
        voice_button.configure(
            state="disabled" if (blocked or continuous) else "normal",
            text="🎙  Konuş" if current_page == "Jarvis" else "🎙  Mikrofon"
        )
    if continuous_button is not None and continuous_button.winfo_exists():
        continuous_button.configure(
            text="■  Dinlemeyi durdur" if continuous else "◉  Sürekli dinle",
            bg=RED if continuous else PANEL_2,
            state="normal" if continuous else ("disabled" if blocked else "normal")
        )


def enable_send():
    global busy
    busy = False
    if root is None or not root.winfo_exists():
        return
    sync_voice_controls()
    if message_entry and message_entry.winfo_exists() and message_entry.cget("state") != "disabled":
        message_entry.focus()
    set_status("Sürekli dinleme açık" if voice_assistant and voice_assistant.is_continuous
               else "Çevrimiçi • Hazır",
               GREEN)


def update_continuous_state(active):
    def update():
        if root is None or not root.winfo_exists():
            return
        sync_voice_controls()
        if not busy:
            set_status("Sürekli dinleme açık" if active else "Çevrimiçi • Hazır",
                       GREEN if active else MUTED)
    root.after(0, update)


def format_web_results(results):
    if not results:
        return "İnternette de sonuç bulamadım. Soruyu farklı kelimelerle tekrar sorabilir misin?"
    lines = ["Bilgi bankamda yoktu; internette bulduğum sonuçlar:"]
    for index, item in enumerate(results, 1):
        lines.append(f"{index}. {item.get('title', 'Başlıksız sonuç')}")
        if item.get("snippet"):
            lines.append(item["snippet"])
        if item.get("url"):
            lines.append("Kaynak: " + item["url"])
        lines.append("")
    lines.append("Not: Bunlar arama sonuçlarının kısa açıklamalarıdır. Önemli bilgileri kaynağından kontrol et.")
    return "\n".join(lines)


def show_answer(answer):
    add_message("REX", answer)
    speak_async(answer, on_done=voice_assistant.resume_continuous)
    enable_send()


def show_error(error_text):
    add_message("HATA", error_text)
    voice_assistant.resume_continuous()
    enable_send()


def execute_pc_action(action):
    try:
        result = run_action(action)
        add_message("REX", result)
        speak_async(result, on_done=voice_assistant.resume_continuous)
    except Exception as error:
        add_message("HATA", str(error))
        voice_assistant.resume_continuous()
    finally:
        enable_send()


def request_pc_permission(action):
    approved = messagebox.askyesno(
        "REX • İşlem onayı",
        describe_action(action) + "\n\nBu işlemi gerçekleştirmeme izin veriyor musun?"
    )
    if approved:
        execute_pc_action(action)
    else:
        message = "İşlem iptal edildi. İznin olmadan hiçbir işlem yapmam."
        add_message("REX", message)
        speak_async(message, on_done=voice_assistant.resume_continuous)
        enable_send()


def recent_ai_history(limit=8):
    """Convert the latest visible chat turns into a compact model history."""
    history = []
    for sender, content in message_history[-18:-1]:
        if sender == "Sen":
            history.append({"role": "user", "content": content})
        elif sender == "REX":
            history.append({"role": "assistant", "content": content})
    return history[-limit:]


def generate_reply(prompt):
    try:
        history = recent_ai_history()
        action = find_action(prompt)
        if action is not None:
            root.after(0, lambda selected=action: request_pc_permission(selected))
            return
        answer = generate_answer(knowledge, stoi, itos, prompt)
        if answer.startswith("Bilgi bankamda bulamadim."):
            try:
                answer = research_web(prompt)
                if answer.startswith("İnternet aramasında sonuç bulunamadı."):
                    cloud_answer = chat_with_ai(prompt, history=history)
                    if cloud_answer:
                        answer = cloud_answer + "\n\nNot: Bu yanıt web kaynağıyla doğrulanamadı."
            except Exception as web_error:
                cloud_answer = chat_with_ai(prompt, history=history)
                if cloud_answer:
                    answer = cloud_answer + "\n\nNot: Web araştırması yapılamadığı için bu yanıt kaynaklarla doğrulanamadı."
                else:
                    answer = ("İnternet araştırması başarısız oldu. Bağlantını kontrol et. Ayrıntı: "
                              + str(web_error))
        root.after(0, lambda result=answer: show_answer(result))
    except Exception as error:
        root.after(0, lambda result=str(error): show_error(result))


def send_message(event=None, preset=None):
    global busy
    if busy:
        return "break"
    prompt = (preset if preset is not None else message_entry.get()).strip()
    if not prompt:
        return "break"
    if voice_assistant and voice_assistant.is_continuous:
        voice_assistant.pause_continuous()
    busy = True
    message_entry.delete(0, tk.END)
    add_message("Sen", prompt)
    send_button.configure(state="disabled")
    voice_button.configure(state="disabled")
    message_entry.configure(state="disabled")
    set_status("REX düşünüyor…", BLUE)
    sync_voice_controls()
    threading.Thread(target=generate_reply, args=(prompt,), daemon=True).start()
    return "break"


def voice_text_received(text):
    if voice_assistant and voice_assistant.is_continuous:
        voice_assistant.pause_continuous()
    def deliver():
        if not root.winfo_exists():
            return
        show_page("Jarvis" if jarvis_mode else "Sohbet")
        add_message("Mikrofon", text)
        message_entry.delete(0, tk.END)
        message_entry.insert(0, text)
        send_message()
    root.after(0, deliver)


def voice_error_received(error_text):
    def deliver():
        if not root.winfo_exists():
            return
        show_page("Jarvis" if jarvis_mode else "Sohbet")
        add_message("SES HATASI", error_text)
        voice_assistant.resume_continuous()
        enable_send()
    root.after(0, deliver)


def start_voice_command():
    if not voice_assistant.listen_async():
        add_message("REX", "Mikrofon şu anda başka bir işlemde.")
        return
    voice_button.configure(state="disabled", text="Dinleniyor…")
    send_button.configure(state="disabled")
    message_entry.configure(state="disabled")
    set_status("Seni dinliyorum…", BLUE)
    sync_voice_controls()


def toggle_continuous_listening():
    if voice_assistant.is_continuous:
        voice_assistant.stop_continuous()
        add_message("REX", "Sürekli dinleme durduruluyor.")
    elif not voice_assistant.start_continuous():
        add_message("REX", "Mikrofon şu anda başka bir işlemde.")


def make_button(parent, text, command, bg=PANEL_2, fg=TEXT, **kwargs):
    return tk.Button(
        parent, text=text, command=command, bg=bg, fg=fg,
        activebackground=bg, activeforeground=fg, relief="flat",
        bd=0, cursor="hand2", font=("Segoe UI", 10, "bold"),
        padx=14, pady=10, **kwargs
    )


def clear_page():
    for child in page_host.winfo_children():
        child.destroy()


def show_page(page):
    global current_page, chat_box, message_entry, send_button, voice_button, continuous_button
    current_page = page
    clear_page()
    for name, button in nav_buttons.items():
        button.configure(bg=PANEL_2 if name == page else SIDEBAR,
                         fg=TEXT if name == page else MUTED)
    if page == "Sohbet":
        build_chat_page()
    elif page == "Araçlar":
        build_tools_page()
    elif page == "Görsel":
        build_image_page()
    elif page == "Araştırma":
        build_research_page()
    elif page == "Jarvis":
        build_jarvis_page()
    elif page == "Ayarlar":
        build_settings_page()
    else:
        build_about_page()
    sync_voice_controls()


def build_chat_page():
    global chat_box, message_entry, send_button, voice_button, continuous_button
    page_host.grid_rowconfigure(1, weight=1)
    page_host.grid_columnconfigure(0, weight=1)

    intro = tk.Frame(page_host, bg=BG)
    intro.grid(row=0, column=0, sticky="ew", padx=28, pady=(22, 12))
    tk.Label(intro, text="SOHBET MERKEZİ", bg=BG, fg=RED,
             font=("Segoe UI", 9, "bold")).pack(anchor="w")
    tk.Label(intro, text="Nasıl yardımcı olabilirim?", bg=BG, fg=TEXT,
             font=("Segoe UI", 22, "bold")).pack(anchor="w", pady=(3, 2))
    tk.Label(intro, text="Yazabilir, konuşabilir veya bilgisayarında bir işlem isteyebilirsin.",
             bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w")

    chat_box = scrolledtext.ScrolledText(
        page_host, font=("Segoe UI", 11), bg=PANEL, fg=TEXT,
        insertbackground=TEXT, wrap=tk.WORD, padx=20, pady=18,
        relief="flat", bd=0, state="disabled"
    )
    chat_box.grid(row=1, column=0, sticky="nsew", padx=28, pady=(4, 12))
    chat_box.tag_config("user_name", foreground="#72aaff", font=("Segoe UI", 10, "bold"))
    chat_box.tag_config("user", foreground="#eaf1ff", spacing3=8)
    chat_box.tag_config("rex_name", foreground="#ff6578", font=("Segoe UI", 10, "bold"))
    chat_box.tag_config("rex", foreground="#e0e8f8", spacing3=8)
    chat_box.tag_config("error_name", foreground="#ff9b69", font=("Segoe UI", 10, "bold"))
    chat_box.tag_config("error", foreground="#ffd0bb", spacing3=8)
    for old_sender, old_message in message_history:
        _render_message(old_sender, old_message)

    composer = tk.Frame(page_host, bg=PANEL, padx=12, pady=12)
    composer.grid(row=2, column=0, sticky="ew", padx=28, pady=(0, 24))
    composer.grid_columnconfigure(0, weight=1)
    message_entry = tk.Entry(composer, font=("Segoe UI", 12), bg="#f4f7ff",
                             fg="#111827", insertbackground="#111827",
                             relief="flat", bd=0)
    message_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10), ipady=12)
    message_entry.bind("<Return>", send_message)
    voice_button = make_button(composer, "🎙  Mikrofon", start_voice_command, BLUE)
    voice_button.grid(row=0, column=1, padx=(0, 7))
    continuous_button = make_button(composer, "◉  Sürekli dinle",
                                    toggle_continuous_listening)
    continuous_button.grid(row=0, column=2, padx=(0, 7))
    send_button = make_button(composer, "Gönder  ➤", send_message, RED)
    send_button.grid(row=0, column=3)
    message_entry.focus()


def toggle_jarvis_mode():
    global jarvis_mode
    jarvis_mode = not jarvis_mode
    if jarvis_mode:
        show_page("Jarvis")
    else:
        show_page("Sohbet")
    if jarvis_mode_button is not None and jarvis_mode_button.winfo_exists():
        jarvis_mode_button.configure(
            text="◈  REX MODU" if jarvis_mode else "◉  JARVIS MODU",
            bg=RED if jarvis_mode else PANEL_2
        )


def build_jarvis_page():
    """Voice-first Jarvis workspace; uses the same chat and permission pipeline."""
    global chat_box, message_entry, send_button, voice_button, continuous_button
    page_host.grid_rowconfigure(1, weight=1)
    page_host.grid_columnconfigure(0, weight=1)
    intro = tk.Frame(page_host, bg=BG)
    intro.grid(row=0, column=0, sticky="ew", padx=28, pady=(22, 12))
    tk.Label(intro, text="JARVIS MODE  •  SESLİ ASİSTAN", bg=BG, fg=RED,
             font=("Segoe UI", 9, "bold")).pack(anchor="w")
    tk.Label(intro, text="Dinliyorum. Nasıl yardımcı olayım?", bg=BG, fg=TEXT,
             font=("Segoe UI", 22, "bold")).pack(anchor="w", pady=(3, 2))
    tk.Label(intro, text="Mikrofonla konuş, yanıtları sesli dinle. Bilgisayar işlemleri yine izninle yapılır.",
             bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w")
    chat_box = scrolledtext.ScrolledText(
        page_host, font=("Segoe UI", 11), bg=PANEL, fg=TEXT,
        insertbackground=TEXT, wrap=tk.WORD, padx=20, pady=18,
        relief="flat", bd=0, state="disabled"
    )
    chat_box.grid(row=1, column=0, sticky="nsew", padx=28, pady=(4, 12))
    chat_box.tag_config("user_name", foreground="#72aaff", font=("Segoe UI", 10, "bold"))
    chat_box.tag_config("user", foreground="#eaf1ff", spacing3=8)
    chat_box.tag_config("rex_name", foreground="#ff6578", font=("Segoe UI", 10, "bold"))
    chat_box.tag_config("rex", foreground="#e0e8f8", spacing3=8)
    chat_box.tag_config("error_name", foreground="#ff9b69", font=("Segoe UI", 10, "bold"))
    chat_box.tag_config("error", foreground="#ffd0bb", spacing3=8)
    for old_sender, old_message in message_history:
        _render_message(old_sender, old_message)
    composer = tk.Frame(page_host, bg=PANEL, padx=12, pady=12)
    composer.grid(row=2, column=0, sticky="ew", padx=28, pady=(0, 24))
    composer.grid_columnconfigure(0, weight=1)
    message_entry = tk.Entry(composer, font=("Segoe UI", 12), bg="#f4f7ff",
                             fg="#111827", insertbackground="#111827", relief="flat", bd=0)
    message_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10), ipady=12)
    message_entry.bind("<Return>", send_message)
    voice_button = make_button(composer, "🎙  Konuş", start_voice_command, BLUE)
    voice_button.grid(row=0, column=1, padx=(0, 7))
    continuous_button = make_button(composer, "◉  Sürekli dinle", toggle_continuous_listening, GREEN)
    continuous_button.grid(row=0, column=2, padx=(0, 7))
    send_button = make_button(composer, "Gönder  ➤", send_message, RED)
    send_button.grid(row=0, column=3)
    message_entry.focus()


def build_tools_page():
    page_host.grid_columnconfigure(0, weight=1)
    page_host.grid_rowconfigure(2, weight=1)
    tk.Label(page_host, text="HIZLI ARAÇLAR", bg=BG, fg=RED,
             font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=28, pady=(25, 4))
    tk.Label(page_host, text="REX neler yapabilir?", bg=BG, fg=TEXT,
             font=("Segoe UI", 22, "bold")).pack(anchor="w", padx=28)
    tk.Label(page_host, text="Her bilgisayar işlemi öncesinde senden izin ister.",
             bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w", padx=28, pady=(4, 18))

    grid = tk.Frame(page_host, bg=BG)
    grid.pack(fill="both", expand=True, padx=28, pady=8)
    cards = [
        ("🌐", "Google'ı aç", "Varsayılan tarayıcıda Google'ı açar.", "Google'ı aç"),
        ("▶", "YouTube'u aç", "YouTube ana sayfasını açar.", "YouTube'u aç"),
        ("▤", "Not Defteri", "Windows Not Defteri'ni başlatır.", "Not Defterini aç"),
        ("▦", "Hesap Makinesi", "Windows hesap makinesini başlatır.", "Hesap makinesini aç"),
        ("▣", "Dosya Gezgini", "Dosyalarını görüntülemeni sağlar.", "Dosya Gezgini'ni aç"),
        ("🔒", "Bilgisayarı kilitle", "Windows oturumunu kilitler.", "Bilgisayarı kilitle"),
    ]
    for index, (symbol, title, desc, command) in enumerate(cards):
        card = tk.Frame(grid, bg=PANEL, padx=18, pady=16)
        card.grid(row=index // 2, column=index % 2, sticky="nsew",
                  padx=(0, 12) if index % 2 == 0 else (0, 0),
                  pady=(0, 12))
        grid.grid_columnconfigure(index % 2, weight=1)
        grid.grid_rowconfigure(index // 2, weight=1)
        tk.Label(card, text=symbol, bg=PANEL, fg=RED,
                 font=("Segoe UI", 22, "bold")).pack(anchor="w")
        tk.Label(card, text=title, bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(8, 3))
        tk.Label(card, text=desc, bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 9), wraplength=260, justify="left").pack(anchor="w")
        make_button(card, "Başlat  →",
                    lambda cmd=command: (show_page("Sohbet"), send_message(preset=cmd)),
                    PANEL_2).pack(anchor="w", pady=(13, 0))



def configure_api_key():
    current = get_api_key()
    value = simpledialog.askstring(
        "REX AI bağlantısı",
        "Pollinations gizli API anahtarını gir. Anahtarın yalnızca bu bilgisayardaki Windows kullanıcı hesabında saklanır.\n\nAnahtar almak için: https://enter.pollinations.ai/keys\n\nBoş bırakırsan mevcut anahtar silinir.",
        initialvalue=current,
        show="*"
    )
    if value is None:
        return
    try:
        set_api_key(value)
        messagebox.showinfo("REX AI", "API anahtarı kaydedildi." if value.strip() else "API anahtarı silindi.")
    except Exception as error:
        messagebox.showerror("REX AI", str(error))


def generate_image_from_ui(prompt, status, preview, path_label, button):
    try:
        path = generate_image(prompt)
        def display():
            try:
                from PIL import Image, ImageTk
                image = Image.open(path)
                image.thumbnail((620, 430))
                photo = ImageTk.PhotoImage(image)
                preview.configure(image=photo, text="")
                preview.image = photo
                path_label.configure(text=f"Kaydedildi: {path}")
                button.configure(state="normal", text="✦  Görsel oluştur")
                status.configure(text="Görsel hazır!", fg=GREEN)
            except Exception as error:
                status.configure(text="Görsel kaydedildi; önizleme açılamadı: " + str(error), fg=RED)
                button.configure(state="normal", text="✦  Görsel oluştur")
        root.after(0, display)
    except Exception as error:
        error_text = str(error)
        def show_error():
            status.configure(text=error_text, fg=RED)
            button.configure(state="normal", text="✦  Görsel oluştur")
        root.after(0, show_error)


def build_image_page():
    page_host.grid_columnconfigure(0, weight=1)
    page_host.grid_rowconfigure(3, weight=1)
    tk.Label(page_host, text="YARATICI STÜDYO", bg=BG, fg=RED,
             font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=28, pady=(24, 4))
    tk.Label(page_host, text="Hayal et. REX çizsin.", bg=BG, fg=TEXT,
             font=("Segoe UI", 22, "bold")).pack(anchor="w", padx=28)
    tk.Label(page_host, text="Türkçe veya İngilizce ayrıntılı bir görsel açıklaması yaz.",
             bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w", padx=28, pady=(4, 14))
    panel = tk.Frame(page_host, bg=PANEL, padx=16, pady=15)
    panel.pack(fill="x", padx=28)
    tk.Label(panel, text="Görsel açıklaması", bg=PANEL, fg=TEXT,
             font=("Segoe UI", 10, "bold")).pack(anchor="w")
    prompt_entry = tk.Entry(panel, font=("Segoe UI", 11), bg="#f4f7ff",
                            fg="#111827", relief="flat", bd=0)
    prompt_entry.pack(fill="x", pady=(8, 10), ipady=11)
    prompt_entry.insert(0, "Fütüristik kırmızı siyah bir tilki maskotu, sinematik ışık, yüksek detay")
    status = tk.Label(panel, text="Görsel oluşturmak için Pollinations API anahtarı gerekir.",
                      bg=PANEL, fg=MUTED, font=("Segoe UI", 9))
    status.pack(anchor="w", pady=(0, 8))
    preview = tk.Label(page_host, text="Görselin burada görünecek", bg=PANEL,
                       fg=MUTED, font=("Segoe UI", 13), padx=20, pady=20)
    preview.pack(fill="both", expand=True, padx=28, pady=(14, 8))
    path_label = tk.Label(page_host, text="", bg=BG, fg=GREEN,
                          font=("Segoe UI", 8), wraplength=750)
    path_label.pack(anchor="w", padx=28, pady=(0, 8))
    def start():
        prompt = prompt_entry.get().strip()
        if len(prompt) < 4:
            messagebox.showwarning("REX Görsel", "Lütfen daha ayrıntılı bir açıklama yaz.")
            return
        button.configure(state="disabled", text="Oluşturuluyor…")
        status.configure(text="REX görseli hazırlıyor. Bu işlem biraz sürebilir…", fg=BLUE)
        threading.Thread(target=generate_image_from_ui,
                         args=(prompt, status, preview, path_label, button),
                         daemon=True).start()
    button = make_button(panel, "✦  Görsel oluştur", start, RED)
    button.pack(anchor="w")


def finish_research(result, status, output, button):
    try:
        if output.winfo_exists():
            output.configure(state="normal")
            output.delete("1.0", tk.END)
            output.insert(tk.END, result)
            output.configure(state="disabled")
            output.see("1.0")
        if status.winfo_exists():
            status.configure(text="Araştırma tamamlandı.", fg=GREEN)
        if button.winfo_exists():
            button.configure(state="normal", text="⌕  Araştırmayı başlat")
    except tk.TclError:
        # The user may have changed pages while the research was running.
        pass


def _research_worker(query, status, output, button):
    try:
        result = research_web(query, max_results=6)
    except Exception as error:
        result = "Araştırma sırasında hata oluştu: " + str(error)
    try:
        root.after(0, lambda: finish_research(result, status, output, button))
    except (tk.TclError, RuntimeError):
        pass


def start_research_from_ui(entry, status, output, button, event=None):
    query = entry.get().strip()
    if len(query) < 2:
        messagebox.showwarning("REX Araştırma", "En az iki karakterlik bir araştırma sorusu yaz.")
        return "break"
    button.configure(state="disabled", text="Araştırılıyor…")
    status.configure(text="Web'de arama yapılıyor; kaynak sayfalar taranıyor…", fg=BLUE)
    output.configure(state="normal")
    output.delete("1.0", tk.END)
    output.insert(tk.END, "REX kaynakları buluyor ve sayfa içeriklerini inceliyor.\nLütfen bekle…")
    output.configure(state="disabled")
    threading.Thread(
        target=_research_worker,
        args=(query, status, output, button),
        daemon=True
    ).start()
    return "break"


def build_research_page():
    global research_entry, research_status, research_output, research_button
    page_host.grid_columnconfigure(0, weight=1)
    page_host.grid_rowconfigure(2, weight=1)

    tk.Label(page_host, text="WEB ARAŞTIRMA MERKEZİ", bg=BG, fg=RED,
             font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=28, pady=(24, 4))
    tk.Label(page_host, text="Derin araştırma", bg=BG, fg=TEXT,
             font=("Segoe UI", 22, "bold")).pack(anchor="w", padx=28)
    tk.Label(
        page_host,
        text="Bir soru yaz. REX birden fazla web kaynağını bulsun, sayfaları tarasın ve kaynaklı bir rapor hazırlasın.",
        bg=BG, fg=MUTED, font=("Segoe UI", 10), wraplength=850, justify="left"
    ).pack(anchor="w", padx=28, pady=(4, 14))

    panel = tk.Frame(page_host, bg=PANEL, padx=14, pady=14)
    panel.pack(fill="x", padx=28, pady=(0, 12))
    panel.grid_columnconfigure(0, weight=1)
    research_entry = tk.Entry(
        panel, font=("Segoe UI", 11), bg="#f4f7ff",
        fg="#111827", insertbackground="#111827", relief="flat", bd=0
    )
    research_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10), ipady=11)
    research_entry.insert(0, "Örnek: Yapay zekâ son bir yılda nasıl gelişti?")
    research_entry.bind(
        "<Return>",
        lambda event: start_research_from_ui(
            research_entry, research_status, research_output, research_button, event
        )
    )
    research_button = make_button(
        panel, "⌕  Araştırmayı başlat",
        lambda: start_research_from_ui(
            research_entry, research_status, research_output, research_button
        ),
        RED
    )
    research_button.grid(row=0, column=1)
    research_status = tk.Label(
        page_host,
        text="En fazla 6 kaynak taranır. AI özeti için Ayarlar bölümünden API anahtarı ekleyebilirsin.",
        bg=BG, fg=MUTED, font=("Segoe UI", 9)
    )
    research_status.pack(anchor="w", padx=28, pady=(0, 8))
    research_output = scrolledtext.ScrolledText(
        page_host, font=("Segoe UI", 10), bg=PANEL, fg=TEXT,
        insertbackground=TEXT, wrap=tk.WORD, padx=18, pady=16,
        relief="flat", bd=0, state="disabled"
    )
    research_output.pack(fill="both", expand=True, padx=28, pady=(0, 20))
    research_output.tag_config("link", foreground="#80b7ff", underline=True)
    research_entry.focus()


def build_settings_page():
    page_host.grid_columnconfigure(0, weight=1)
    tk.Label(page_host, text="KİŞİSELLEŞTİRME", bg=BG, fg=RED,
             font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=28, pady=(25, 4))
    tk.Label(page_host, text="Ayarlar", bg=BG, fg=TEXT,
             font=("Segoe UI", 22, "bold")).pack(anchor="w", padx=28)
    tk.Label(page_host, text="REX'in ses ve çalışma özellikleri.",
             bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w", padx=28, pady=(4, 18))

    def setting_card(title, description, action_text, command):
        card = tk.Frame(page_host, bg=PANEL, padx=18, pady=16)
        card.pack(fill="x", padx=28, pady=(0, 12))
        left = tk.Frame(card, bg=PANEL)
        left.pack(side="left", fill="x", expand=True)
        tk.Label(left, text=title, bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 12, "bold")).pack(anchor="w")
        tk.Label(left, text=description, bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 9), wraplength=500, justify="left").pack(anchor="w", pady=(4, 0))
        make_button(card, action_text, command).pack(side="right", padx=(12, 0))

    setting_card("Tek seferlik sesli komut",
                 "Mikrofonu açar ve söylediğin komutu REX'e iletir.",
                 "Mikrofonu dene", lambda: (show_page("Sohbet"), start_voice_command()))
    setting_card("Sürekli dinleme",
                 "Etkinleştirildiğinde REX seni dinler. Durdurmak istediğinde sohbet ekranından kapatabilirsin.",
                 "Sohbete git", lambda: show_page("Sohbet"))
    setting_card("REX AI bağlantısı",
                 "Pollinations API anahtarını yalnızca bu Windows kullanıcı hesabındaki yerel ayar dosyasında saklar. Anahtar olmadan otomatik AI sentezi ve yeni görsel üretimi çalışmaz.",
                 "API anahtarını ayarla", configure_api_key)
    setting_card("İnternet araştırması",
                 "Bilgi bankasında cevap bulunamazsa web araması yapar ve bulunan kaynakları gösterir.",
                 "Bilgi", lambda: messagebox.showinfo("İnternet araştırması",
                    "REX, yerel bilgi bankasında cevap bulamazsa internetten arama yapar."))
    setting_card("Güvenli bilgisayar kontrolü",
                 "Uygulama açma, klasör ve web işlemleri senden onay alınmadan başlatılmaz.",
                 "Güvenlik", lambda: messagebox.showinfo("Güvenlik",
                    "REX serbest CMD veya PowerShell komutu çalıştırmaz. Desteklenen her işlem için onay ister."))


def build_about_page():
    page_host.grid_columnconfigure(0, weight=1)
    center = tk.Frame(page_host, bg=BG)
    center.pack(expand=True)
    tk.Label(center, text="REX", bg=BG, fg=RED,
             font=("Segoe UI", 44, "bold")).pack()
    tk.Label(center, text="REX STUDIOS", bg=BG, fg=TEXT,
             font=("Segoe UI", 13, "bold")).pack(pady=(0, 8))
    tk.Label(center, text="Kişisel masaüstü asistanın", bg=BG, fg=MUTED,
             font=("Segoe UI", 11)).pack()
    tk.Label(center, text="Sürüm 3.3.0  •  Türkçe ses  •  JARVIS  •  Derin araştırma  •  Görsel üretimi",
             bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(pady=(18, 4))
    tk.Label(center, text="Bilgisayarındaki işlemler senin izninle yapılır.",
             bg=BG, fg=GREEN, font=("Segoe UI", 10, "bold")).pack()


def draw_fox_logo(parent):
    canvas = tk.Canvas(parent, width=46, height=46, bg=SIDEBAR, highlightthickness=0)
    canvas.pack(side="left", padx=(15, 9), pady=12)
    canvas.create_oval(2, 2, 44, 44, fill="#080d19", outline=RED, width=2)
    canvas.create_polygon(8, 21, 11, 6, 23, 16, 35, 6, 38, 21, 34, 35,
                          23, 42, 12, 35, fill="#e52d45", outline="#ff7181")
    canvas.create_polygon(13, 26, 21, 23, 23, 30, 17, 29, fill="white")
    canvas.create_polygon(33, 26, 25, 23, 23, 30, 29, 29, fill="white")
    canvas.create_polygon(18, 34, 28, 34, 23, 38, fill="#f5f6fa")


def build_shell():
    global sidebar, page_host, status_label, jarvis_mode_button
    root.configure(bg=BG)
    root.grid_columnconfigure(1, weight=1)
    root.grid_rowconfigure(1, weight=1)

    sidebar = tk.Frame(root, bg=SIDEBAR, width=220)
    sidebar.grid(row=0, column=0, rowspan=2, sticky="nsw")
    sidebar.grid_propagate(False)
    brand = tk.Frame(sidebar, bg=SIDEBAR)
    brand.pack(fill="x")
    draw_fox_logo(brand)
    brand_text = tk.Frame(brand, bg=SIDEBAR)
    brand_text.pack(side="left", pady=10)
    tk.Label(brand_text, text="REX AI", bg=SIDEBAR, fg=TEXT,
             font=("Segoe UI", 16, "bold")).pack(anchor="w")
    tk.Label(brand_text, text="REX STUDIOS", bg=SIDEBAR, fg=MUTED,
             font=("Segoe UI", 8, "bold")).pack(anchor="w")

    tk.Label(sidebar, text="ÇALIŞMA ALANI", bg=SIDEBAR, fg="#71819e",
             font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=18, pady=(25, 8))
    nav_buttons.clear()
    for name, symbol in [("Sohbet", "◈"), ("Araştırma", "⌕"), ("Araçlar", "⌘"), ("Görsel", "✦"), ("Ayarlar", "⚙"), ("Hakkında", "ⓘ")]:
        button = tk.Button(sidebar, text=f"   {symbol}    {name}", anchor="w",
                           bg=PANEL_2 if name == "Sohbet" else SIDEBAR,
                           fg=TEXT if name == "Sohbet" else MUTED,
                           activebackground=PANEL_2, activeforeground=TEXT,
                           relief="flat", bd=0, cursor="hand2",
                           font=("Segoe UI", 10, "bold"), padx=10, pady=13,
                           command=lambda selected=name: show_page(selected))
        button.pack(fill="x", padx=10, pady=3)
        nav_buttons[name] = button

    footer = tk.Frame(sidebar, bg=SIDEBAR)
    footer.pack(side="bottom", fill="x", padx=16, pady=18)
    tk.Frame(footer, bg="#283650", height=1).pack(fill="x", pady=(0, 12))
    tk.Label(footer, text="●  REX hazır", bg=SIDEBAR, fg=GREEN,
             font=("Segoe UI", 9, "bold")).pack(anchor="w")
    tk.Label(footer, text="Sürüm 3.3.0", bg=SIDEBAR, fg=MUTED,
             font=("Segoe UI", 8)).pack(anchor="w", pady=(4, 0))

    topbar = tk.Frame(root, bg="#111a2d", height=54)
    topbar.grid(row=0, column=1, sticky="ew")
    topbar.grid_propagate(False)
    tk.Label(topbar, text="Kişisel AI asistanın", bg="#111a2d", fg=MUTED,
             font=("Segoe UI", 10)).pack(side="left", padx=24, pady=16)
    status_label = tk.Label(topbar, text="Çevrimiçi • Hazır", bg="#111a2d",
                            fg=GREEN, font=("Segoe UI", 9, "bold"))
    status_label.pack(side="right", padx=(12, 22))
    jarvis_mode_button = tk.Button(
        topbar, text="◉  JARVIS MODU", command=toggle_jarvis_mode,
        bg=RED, fg="white", activebackground="#c92d43", activeforeground="white",
        relief="flat", bd=0, cursor="hand2",
        font=("Segoe UI", 9, "bold"), padx=15, pady=8
    )
    jarvis_mode_button.pack(side="right", padx=(0, 8), pady=8)

    page_host = tk.Frame(root, bg=BG)
    page_host.grid(row=1, column=1, sticky="nsew")


def main():
    global root, voice_assistant, knowledge, stoi, itos
    root = tk.Tk()
    root.title("REX AI 3.3 • REX Studios")
    root.geometry("1180x780")
    root.minsize(900, 620)
    icon_path = app_root() / "assets" / "rex.ico"
    if icon_path.is_file():
        try:
            root.iconbitmap(str(icon_path))
        except tk.TclError:
            pass
    build_shell()
    try:
        knowledge, stoi, itos = load_rex()
        voice_assistant = VoiceAssistant(voice_text_received, voice_error_received,
                                         update_continuous_state)
        show_page("Sohbet")
        add_message("REX", "Merhaba! Ben REX 3.3. Türkçe sesli asistan, JARVIS modu, derin web araştırması ve görsel stüdyosu hazır. AI anahtarı eklersen kaynaklı araştırma özetleri ve görsel üretimi kullanabilirim. Bilgisayarındaki işlemler için önce senden izin isterim.")
    except Exception as error:
        messagebox.showerror("REX başlatma hatası", str(error))
        root.destroy()
        return
    root.mainloop()


if __name__ == "__main__":
    main()
