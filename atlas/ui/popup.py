from __future__ import annotations

import logging
import threading
import tkinter as tk
from tkinter import scrolledtext

import httpx

logger = logging.getLogger(__name__)

ATLAS_URL = "http://127.0.0.1:7823"

_window_lock = threading.Lock()
_window_open = False


def _send_message(user_input: tk.Entry, chat_display: scrolledtext.ScrolledText):
    text = user_input.get().strip()
    if not text:
        return
    user_input.delete(0, tk.END)
    chat_display.configure(state=tk.NORMAL)
    chat_display.insert(tk.END, f"\nYou: {text}\n", "user")
    chat_display.configure(state=tk.DISABLED)
    chat_display.see(tk.END)

    def _call():
        try:
            resp = httpx.post(f"{ATLAS_URL}/chat", json={"text": text}, timeout=120.0)
            resp.raise_for_status()
            reply = resp.json().get("reply", "(no response)")
        except Exception as e:
            reply = f"[Error: {e}]"

        chat_display.after(0, _insert_reply, chat_display, reply)

    threading.Thread(target=_call, daemon=True).start()


def _insert_reply(chat_display: scrolledtext.ScrolledText, reply: str):
    chat_display.configure(state=tk.NORMAL)
    chat_display.insert(tk.END, f"\nAtlas: {reply}\n", "assistant")
    chat_display.configure(state=tk.DISABLED)
    chat_display.see(tk.END)


def show_popup():
    global _window_open
    with _window_lock:
        if _window_open:
            return
        _window_open = True

    def _run():
        global _window_open
        root = tk.Tk()
        root.title("Atlas")
        root.geometry("600x400")
        root.configure(bg="#1e1e2e")
        root.attributes("-topmost", True)

        chat_display = scrolledtext.ScrolledText(
            root,
            wrap=tk.WORD,
            state=tk.DISABLED,
            bg="#1e1e2e",
            fg="#cdd6f4",
            font=("Consolas", 11),
            insertbackground="#cdd6f4",
            relief=tk.FLAT,
            padx=10,
            pady=10,
        )
        chat_display.tag_configure("user", foreground="#89b4fa")
        chat_display.tag_configure("assistant", foreground="#a6e3a1")
        chat_display.pack(fill=tk.BOTH, expand=True, padx=8, pady=(8, 0))

        input_frame = tk.Frame(root, bg="#1e1e2e")
        input_frame.pack(fill=tk.X, padx=8, pady=8)

        user_input = tk.Entry(
            input_frame,
            bg="#313244",
            fg="#cdd6f4",
            font=("Consolas", 12),
            insertbackground="#cdd6f4",
            relief=tk.FLAT,
        )
        user_input.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=6)
        user_input.focus_set()

        send_btn = tk.Button(
            input_frame,
            text="Send",
            bg="#89b4fa",
            fg="#1e1e2e",
            font=("Consolas", 11, "bold"),
            relief=tk.FLAT,
            command=lambda: _send_message(user_input, chat_display),
        )
        send_btn.pack(side=tk.RIGHT, padx=(8, 0), ipady=4, ipadx=8)

        user_input.bind("<Return>", lambda e: _send_message(user_input, chat_display))
        root.bind("<Escape>", lambda e: root.destroy())

        chat_display.configure(state=tk.NORMAL)
        chat_display.insert(tk.END, "Atlas ready. Type a message or press Escape to close.\n", "assistant")
        chat_display.configure(state=tk.DISABLED)

        def _on_close():
            global _window_open
            _window_open = False
            root.destroy()

        root.protocol("WM_DELETE_WINDOW", _on_close)
        root.mainloop()
        _window_open = False

    threading.Thread(target=_run, daemon=True).start()
