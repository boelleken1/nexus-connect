import os
import queue
import sys
import tkinter as tk
from typing import Callable

from nexus_agent import __version__
from nexus_agent.assets import asset_path
<<<<<<< HEAD
from nexus_agent import eggs as egg_clicks
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
from nexus_agent.ui import theme
from nexus_agent.ui.base import CountdownView, ReadyView

GWL_EXSTYLE = -20
WS_EX_NOACTIVATE = 0x08000000
WS_EX_TOOLWINDOW = 0x00000080
PUMP_MS = 40

STATE_TEXT = {
    "signed_out": ("Signed out", theme.MUTED),
    "connecting": ("Connecting", theme.CANDLE),
    "online": ("Online and waiting for broadcasts", theme.ECTO),
    "reconnecting": ("Reconnecting", theme.CANDLE),
    "replaced": ("Replaced by another agent", theme.BLOOD),
}


def no_activate(window: tk.Toplevel) -> None:
    if sys.platform != "win32":
        return
    try:
        import ctypes

        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id()) or window.winfo_id()
        style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_NOACTIVATE)
    except Exception:
        return


class TkUi:
<<<<<<< HEAD
    def __init__(self, settings: dict, on_login: Callable, on_logout: Callable, on_quit: Callable, on_settings: Callable, on_check: Callable | None = None, root: tk.Misc | None = None, on_status: Callable | None = None, on_log: Callable | None = None) -> None:
        self.embedded = root is not None
        self.egg_handler: Callable[[str], object] | None = None
        self._ghost_clicks = egg_clicks.ClickStreak(3)
        self._beyond_clicks = egg_clicks.ClickStreak(5)
        self.on_status = on_status
        self.on_log = on_log
=======
    def __init__(self, settings: dict, on_login: Callable, on_logout: Callable, on_quit: Callable, on_settings: Callable, on_check: Callable | None = None) -> None:
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        self.on_check = on_check
        self.on_login = on_login
        self.on_logout = on_logout
        self.on_quit = on_quit
        self.on_settings = on_settings
        self._queue: queue.Queue = queue.Queue()
        self._countdown: tk.Toplevel | None = None
        self._ready: tk.Toplevel | None = None
        self._countdown_widgets: dict = {}
        self._ready_after: str | None = None
        self._ready_deadline = 0
        self._images: list[tk.PhotoImage] = []
<<<<<<< HEAD
        if root is not None:
            self.root = root
        else:
            self.root = tk.Tk()
            self.root.title(f"Nexus Connect Agent {__version__}")
            self.root.configure(bg=theme.VOID)
            self.root.geometry("480x800")
            self.root.minsize(440, 760)
            self.root.protocol("WM_DELETE_WINDOW", self._close_main)
            self._icon()
            self._build_main(settings)
=======
        self.root = tk.Tk()
        self.root.title(f"Nexus Connect Agent {__version__}")
        self.root.configure(bg=theme.VOID)
        self.root.geometry("480x800")
        self.root.minsize(440, 760)
        self.root.protocol("WM_DELETE_WINDOW", self._close_main)
        self._icon()
        self._build_main(settings)
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        self.root.after(PUMP_MS, self._pump)

    def _image(self, name: str) -> tk.PhotoImage | None:
        try:
            image = tk.PhotoImage(file=str(asset_path(name)))
        except tk.TclError:
            return None
        self._images.append(image)
        return image

    def _cropped(self, name: str, x1: int, y1: int, x2: int, y2: int) -> tk.PhotoImage | None:
        source = self._image(name)
        if source is None:
            return None
        try:
            target = tk.PhotoImage(width=x2 - x1, height=y2 - y1)
            target.tk.call(target, "copy", source, "-from", x1, y1, x2, y2, "-to", 0, 0)
        except tk.TclError:
            return source
        self._images.append(target)
        return target

    def _icon(self) -> None:
        if sys.platform == "win32":
            try:
                self.root.iconbitmap(str(asset_path("nexus.ico")))
                return
            except tk.TclError:
                pass
        logo = self._image("logo-64.png")
        if logo:
            self.root.iconphoto(True, logo)

    def _label(self, parent, text="", fg=theme.TEXT, size=10, bold=False, **kw) -> tk.Label:
        return tk.Label(parent, text=text, bg=kw.pop("bg", parent["bg"]), fg=fg, font=(theme.FONT, size, "bold" if bold else "normal"), **kw)

    def _entry(self, parent, show: str = "") -> tk.Entry:
        return tk.Entry(
            parent, bg=theme.VOID, fg=theme.TEXT, insertbackground=theme.EMBER, relief="flat", show=show,
            highlightthickness=1, highlightbackground=theme.LINE, highlightcolor=theme.EMBER, font=(theme.FONT, 10),
        )

    def _button(self, parent, text, command, primary=False, danger=False, **kw) -> tk.Button:
        bg = theme.EMBER if primary else theme.BLOOD if danger else theme.PANEL
        fg = theme.VOID if (primary or danger) else theme.TEXT
        return tk.Button(
            parent, text=text, command=command, bg=bg, fg=fg, activebackground=theme.EMBER_SOFT, activeforeground=theme.VOID,
            relief="flat", bd=0, padx=14, pady=8, cursor="hand2", font=(theme.FONT, 10, "bold"), **kw,
        )

    def _build_main(self, settings: dict) -> None:
        root = self.root
        banner = self._cropped("banner-440.png", 0, 45, 440, 185)
        if banner:
            tk.Label(root, image=banner, bg=theme.VOID, bd=0).pack(fill="x")
        body = tk.Frame(root, bg=theme.CRYPT, highlightthickness=1, highlightbackground=theme.LINE)
        body.pack(fill="both", expand=True, padx=14, pady=(0, 14))
<<<<<<< HEAD
        title = self._label(body, "Nexus Connect Agent", size=14, bold=True)
        title.pack(anchor="w", padx=16, pady=(14, 0))
        title.bind("<Button-1>", lambda _e: self._egg_click(self._beyond_clicks, "beyond"))
=======
        self._label(body, "Nexus Connect Agent", size=14, bold=True).pack(anchor="w", padx=16, pady=(14, 0))
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        self._label(body, "Prepares broadcasts for Emergency Hamburg. You always run the command yourself.", fg=theme.MUTED, size=9, wraplength=400, justify="left").pack(anchor="w", padx=16, pady=(2, 10))

        form = tk.Frame(body, bg=theme.CRYPT)
        form.pack(fill="x", padx=16)
        self._label(form, "Server address (leave it when Nexus Connect runs on this computer)", fg=theme.MUTED, size=9).pack(anchor="w")
        self.server = self._entry(form)
        self.server.pack(fill="x", ipady=5, pady=(2, 8))
        self.server.insert(0, settings.get("server_url", "") or "http://127.0.0.1:8080")
        self._label(form, "Pairing code (only for a server on another computer)", fg=theme.MUTED, size=9).pack(anchor="w")
        self.code = self._entry(form)
        self.code.pack(fill="x", ipady=5, pady=(2, 8))
        self.code.bind("<Return>", lambda _e: self._login())
        self.pw_toggle = tk.Button(
            form, text="Use a password instead", command=self._toggle_password, bg=theme.CRYPT, fg=theme.EMBER_SOFT, activebackground=theme.CRYPT,
            activeforeground=theme.TEXT, relief="flat", bd=0, cursor="hand2", font=(theme.FONT, 9, "underline"), anchor="w",
        )
        self.pw_toggle.pack(anchor="w")
        self.pw_frame = tk.Frame(form, bg=theme.CRYPT)
        self._label(self.pw_frame, "Email or username", fg=theme.MUTED, size=9).pack(anchor="w")
        self.username = self._entry(self.pw_frame)
        self.username.pack(fill="x", ipady=5, pady=(2, 8))
        self.username.insert(0, settings.get("username", ""))
        self._label(self.pw_frame, "Password", fg=theme.MUTED, size=9).pack(anchor="w")
        self.password = self._entry(self.pw_frame, show="•")
        self.password.pack(fill="x", ipady=5, pady=(2, 8))
        self.password.bind("<Return>", lambda _e: self._login())
        self._password_open = False
        if settings.get("username"):
            self._toggle_password()

        self.sign_button = self._button(form, "Sign in", self._login, primary=True)
        self.sign_button.pack(fill="x", pady=(4, 0))

        self.state_label = self._label(body, "", size=10, bold=True)
        self.state_label.pack(anchor="w", padx=16, pady=(12, 0))
<<<<<<< HEAD
        self.state_label.bind("<Button-1>", lambda _e: self._egg_click(self._ghost_clicks, "ghost"))
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        self.detail_label = self._label(body, "", fg=theme.MUTED, size=9, wraplength=400, justify="left")
        self.detail_label.pack(anchor="w", padx=16)
        self.set_connection("signed_out")

        opts = tk.LabelFrame(body, text=" Options ", bg=theme.CRYPT, fg=theme.EMBER_SOFT, bd=1, relief="solid", font=(theme.FONT, 9))
        opts.configure(highlightbackground=theme.LINE)
        opts.pack(fill="x", padx=16, pady=12)
        self.focus_var = tk.BooleanVar(value=settings.get("focus_game", True))
        self.paste_var = tk.BooleanVar(value=settings.get("auto_paste", False))
        for var, text in ((self.focus_var, "Bring the Roblox window to the front"), (self.paste_var, "Experimental: send a paste keystroke (unverified)")):
            tk.Checkbutton(
                opts, text=text, variable=var, command=self._settings_changed, bg=theme.CRYPT, fg=theme.TEXT, selectcolor=theme.VOID,
                activebackground=theme.CRYPT, activeforeground=theme.EMBER_SOFT, font=(theme.FONT, 9), anchor="w",
            ).pack(fill="x", padx=8, pady=2)
        self._button(opts, "Check Roblox", self._check_roblox).pack(anchor="w", padx=8, pady=(6, 2))
        self._label(opts, "Command panel hotkey (optional, never presses Enter)", fg=theme.MUTED, size=8).pack(anchor="w", padx=8, pady=(6, 0))
        self.hotkey = self._entry(opts)
        self.hotkey.pack(fill="x", padx=8, pady=(2, 8), ipady=4)
        self.hotkey.insert(0, settings.get("panel_hotkey", ""))
        self.hotkey.bind("<FocusOut>", lambda _e: self._settings_changed())

        self._label(body, "Log", fg=theme.MUTED, size=9).pack(anchor="w", padx=16)
        self.log = tk.Text(body, height=4, bg=theme.VOID, fg=theme.TEXT, relief="flat", font=(theme.MONO, 9), state="disabled", wrap="word", highlightthickness=1, highlightbackground=theme.LINE)
        self.log.pack(fill="both", expand=True, padx=16, pady=(2, 14))
        for tone, color in theme.TONES.items():
            self.log.tag_configure(tone, foreground=color)

<<<<<<< HEAD
    def _egg_click(self, streak, egg: str) -> None:
        if streak.hit() and self.egg_handler is not None:
            self.egg_handler(egg)

=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    def _login(self) -> None:
        if self.sign_button["text"] == "Sign out":
            self.on_logout()
            return
        self.sign_button.configure(state="disabled", text="Signing in")
        code = "" if self._password_open else self.code.get()
        self.on_login(self.server.get(), self.username.get() if self._password_open else "", self.password.get() if self._password_open else "", code)

    def _toggle_password(self) -> None:
        self._password_open = not self._password_open
        if self._password_open:
            self.pw_frame.pack(fill="x", after=self.pw_toggle)
            self.pw_toggle.configure(text="Use a pairing code instead")
        else:
            self.pw_frame.pack_forget()
            self.pw_toggle.configure(text="Use a password instead")

    def _check_roblox(self) -> None:
        lines = self.on_check() if self.on_check else []
        if lines:
            self.notify("Roblox windows found:", "ok")
            for line in lines:
                self.notify(line, "ok" if line.startswith("MATCH") else "info")
        else:
            self.notify("No Roblox window found. Start Roblox and join the game, then press Check Roblox again.", "error")

    def _settings_changed(self) -> None:
        self.on_settings({"focus_game": self.focus_var.get(), "auto_paste": self.paste_var.get(), "panel_hotkey": self.hotkey.get()})

    def _close_main(self) -> None:
        self.on_quit()

    def run(self) -> None:
        self.root.mainloop()

    def _call(self, fn: Callable) -> None:
        self._queue.put(fn)

    def _pump(self) -> None:
        try:
            while True:
                self._queue.get_nowait()()
        except queue.Empty:
            pass
        except tk.TclError:
            return
        self.root.after(PUMP_MS, self._pump)

    def quit(self) -> None:
        self._call(self._destroy)

    def _destroy(self) -> None:
        try:
            self.root.destroy()
        except tk.TclError:
            return

    def login_finished(self, ok: bool, message: str = "") -> None:
        def apply() -> None:
<<<<<<< HEAD
            if self.embedded:
                if not ok and message and self.on_log:
                    self.on_log(message, "error")
                return
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
            if ok:
                self.sign_button.configure(state="normal", text="Sign out")
                self.password.delete(0, "end")
                self.code.delete(0, "end")
            else:
                self.sign_button.configure(state="normal", text="Sign in")
                if message:
                    self.notify(message, "error")
        self._call(apply)

    def signed_out(self) -> None:
<<<<<<< HEAD
        if self.embedded:
            self._call(lambda: self.on_status("signed_out", "") if self.on_status else None)
            return
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        self._call(lambda: self.sign_button.configure(state="normal", text="Sign in"))

    def set_connection(self, state: str, detail: str = "") -> None:
        def apply() -> None:
<<<<<<< HEAD
            if self.embedded:
                if self.on_status:
                    self.on_status(state, detail)
                return
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
            text, color = STATE_TEXT.get(state, (state, theme.MUTED))
            self.state_label.configure(text=text, fg=color)
            self.detail_label.configure(text=detail)
            if state in ("signed_out", "replaced"):
                self.sign_button.configure(state="normal", text="Sign in")
        self._call(apply)

    def notify(self, text: str, tone: str = "info") -> None:
        def apply() -> None:
<<<<<<< HEAD
            if self.embedded:
                if self.on_log:
                    self.on_log(text, tone)
                return
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
            self.log.configure(state="normal")
            self.log.insert("end", text + "\n", tone if tone in theme.TONES else "info")
            self.log.see("end")
            self.log.configure(state="disabled")
        self._call(apply)

    def _toplevel(self, title: str, width: int, height: int) -> tk.Toplevel:
        window = tk.Toplevel(self.root)
        window.title(title)
        window.configure(bg=theme.CRYPT, highlightthickness=2, highlightbackground=theme.EMBER)
        window.attributes("-topmost", True)
        window.resizable(False, False)
        x = (window.winfo_screenwidth() - width) // 2
        window.geometry(f"{width}x{height}+{x}+80")
        return window

    def show_countdown(self, view: CountdownView, on_cancel: Callable[[], None]) -> None:
<<<<<<< HEAD
        if self.embedded:
            return
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        def apply() -> None:
            self._close_countdown()
            window = self._toplevel("Nexus broadcast", 440, 380)
            window.protocol("WM_DELETE_WINDOW", on_cancel)
            logo = self._image("logo-64.png")
            head = tk.Frame(window, bg=theme.CRYPT)
            head.pack(fill="x", padx=18, pady=(16, 6))
            if logo:
                tk.Label(head, image=logo, bg=theme.CRYPT).pack(side="left", padx=(0, 10))
            titles = tk.Frame(head, bg=theme.CRYPT)
            titles.pack(side="left", fill="x")
            self._label(titles, "Broadcast starting", size=13, bold=True).pack(anchor="w")
            number = tk.Label(window, text=str(view.total_seconds), bg=theme.CRYPT, fg=theme.EMBER, font=(theme.FONT, 64, "bold"))
            number.pack(pady=(4, 0))
            canvas = tk.Canvas(window, height=8, bg=theme.VOID, highlightthickness=0)
            canvas.pack(fill="x", padx=24)
            self._label(window, view.message[:120] + ("..." if len(view.message) > 120 else ""), fg=theme.TEXT, size=10, wraplength=390).pack(pady=(10, 0))
            self._label(window, "Nothing is copied or pasted until the countdown ends.", fg=theme.MUTED, size=9).pack(pady=(4, 8))
            self._button(window, "Cancel broadcast", on_cancel, danger=True).pack(pady=(0, 14), ipadx=16)
            self._countdown = window
            self._countdown_widgets = {"number": number, "canvas": canvas, "total": view.total_seconds}
            no_activate(window)
        self._call(apply)

    def update_countdown(self, remaining: float) -> None:
        def apply() -> None:
            widgets = self._countdown_widgets
            if not self._countdown or not widgets:
                return
            widgets["number"].configure(text=str(max(0, int(remaining + 0.999))))
            canvas = widgets["canvas"]
            canvas.delete("all")
            width = max(1, canvas.winfo_width())
            fraction = max(0.0, min(1.0, remaining / max(1, widgets["total"])))
            canvas.create_rectangle(0, 0, int(width * fraction), 8, fill=theme.EMBER, width=0)
        self._call(apply)

    def _close_countdown(self) -> None:
        if self._countdown is not None:
            try:
                self._countdown.destroy()
            except tk.TclError:
                pass
        self._countdown = None
        self._countdown_widgets = {}

    def close_countdown(self) -> None:
        self._call(self._close_countdown)

    def show_ready(self, view: ReadyView, on_confirm: Callable[[], None], on_discard: Callable[[], None]) -> None:
<<<<<<< HEAD
        if self.embedded:
            return
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        def apply() -> None:
            self._close_ready()
            window = self._toplevel("Nexus broadcast ready", 520, 470)
            window.protocol("WM_DELETE_WINDOW", on_discard)
            self._label(window, "Command ready. Not run yet.", size=14, bold=True, fg=theme.CANDLE).pack(anchor="w", padx=18, pady=(16, 2))
            if view.pasted:
                steps = "A paste keystroke was sent to the game. Nexus cannot verify it landed. Check the command panel, then run it yourself."
            elif view.focused:
                steps = "Roblox was brought to the front and the command is on your clipboard. Open the EH command panel, paste (Ctrl+V) and run it yourself."
            else:
                steps = "The command is on your clipboard but the Roblox window could not be focused. Switch to it, open the EH command panel, paste and run it yourself."
            self._label(window, steps, fg=theme.TEXT, size=10, wraplength=480, justify="left").pack(anchor="w", padx=18)
            box = tk.Text(window, height=4, bg=theme.VOID, fg=theme.EMBER_SOFT, font=(theme.MONO, 10), relief="flat", wrap="word", highlightthickness=1, highlightbackground=theme.LINE)
            box.insert("1.0", view.command)
            box.configure(state="disabled")
            box.pack(fill="x", padx=18)
            timer = self._label(window, "", fg=theme.MUTED, size=9)
            timer.pack(anchor="w", padx=18, pady=(8, 0))
            self._label(window, "Press the button below only after you have actually run the command. Nexus Connect cannot see inside the game.", fg=theme.MUTED, size=9, wraplength=480, justify="left").pack(anchor="w", padx=18, pady=(2, 10))
            row = tk.Frame(window, bg=theme.CRYPT)
            row.pack(fill="x", padx=18, pady=(0, 16))
            self._button(row, "I ran it", on_confirm, primary=True).pack(side="left", ipadx=10)
            self._button(row, "Discard", on_discard).pack(side="left", padx=8)
            self._ready = window
            self._ready_deadline = view.deadline_seconds
            self._tick_ready(timer)
            no_activate(window)
        self._call(apply)

    def _tick_ready(self, timer: tk.Label) -> None:
        if not self._ready:
            return
        minutes, seconds = divmod(max(0, self._ready_deadline), 60)
        timer.configure(text=f"Waiting for you: {minutes}:{seconds:02d} left")
        self._ready_deadline -= 1
        self._ready_after = self.root.after(1000, lambda: self._tick_ready(timer))

    def _close_ready(self) -> None:
        if self._ready_after:
            try:
                self.root.after_cancel(self._ready_after)
            except tk.TclError:
                pass
            self._ready_after = None
        if self._ready is not None:
            try:
                self._ready.destroy()
            except tk.TclError:
                pass
        self._ready = None

    def close_ready(self) -> None:
        self._call(self._close_ready)


def available() -> bool:
    if sys.platform == "win32":
        return True
    return bool(os.environ.get("DISPLAY"))


__all__ = ["TkUi", "available"]
