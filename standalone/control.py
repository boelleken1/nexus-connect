import tkinter as tk
from typing import Callable

from nexus_agent.eggs import ClickStreak
from nexus_agent.ui import theme

AGENT_TEXT = {
    "waiting": ("Waiting for Roblox", theme.MUTED),
    "starting": ("Starting the agent", theme.CANDLE),
    "active": ("Agent running", theme.ECTO),
    "stopping": ("Stopping the agent", theme.CANDLE),
    "error": ("Agent problem", theme.BLOOD),
    "blocked": ("Agent needs a pairing code", theme.CANDLE),
    "connecting": ("Agent connecting", theme.CANDLE),
    "online": ("Agent online and waiting for broadcasts", theme.ECTO),
    "reconnecting": ("Agent reconnecting", theme.CANDLE),
    "signed_out": ("Agent stopped", theme.MUTED),
    "replaced": ("Agent replaced by another one", theme.BLOOD),
}


class ControlWindow:
    def __init__(
        self,
        root: tk.Tk,
        version: str,
        on_open: Callable[[], None],
        on_check: Callable[[], None],
        on_install: Callable[[], None],
        on_quit: Callable[[], None],
        join_url: str = "",
        on_pair: Callable[[str], None] | None = None,
        on_use_here: Callable[[], None] | None = None,
        on_egg: Callable[[str], object] | None = None,
    ) -> None:
        self.root = root
        self.on_egg = on_egg
        self._ghost = ClickStreak(3)
        self._beyond = ClickStreak(5)
        self.on_check = on_check
        self.on_install = on_install
        self.window = tk.Toplevel(root)
        window = self.window
        window.title(f"Nexus Connect {version}")
        window.configure(bg=theme.VOID)
        window.geometry("440x560")
        window.minsize(420, 520)
        window.protocol("WM_DELETE_WINDOW", window.iconify)
        self._images: list = []
        try:
            from nexus_agent.assets import asset_path

            icon = tk.PhotoImage(file=str(asset_path("logo-64.png")))
            window.iconphoto(True, icon)
            self._images.append(icon)
        except Exception:
            pass
        body = tk.Frame(window, bg=theme.CRYPT, highlightthickness=1, highlightbackground=theme.LINE)
        body.pack(fill="both", expand=True, padx=12, pady=12)
        title = self._label(body, "Nexus Connect", size=14, bold=True)
        title.pack(anchor="w", padx=16, pady=(14, 0))
        title.bind("<Button-1>", lambda _e: self._egg(self._beyond, "beyond"))
        subtitle = f"Connected to {join_url}" if join_url else "This computer is the server."
        self._label(body, subtitle, fg=theme.MUTED, size=9).pack(anchor="w", padx=16, pady=(2, 10))

        self._label(body, "Agent", fg=theme.EMBER_SOFT, size=10, bold=True).pack(anchor="w", padx=16)
        self.agent_label = self._label(body, "", size=10, bold=True)
        self.agent_label.pack(anchor="w", padx=16, pady=(2, 0))
        self.agent_label.bind("<Button-1>", lambda _e: self._egg(self._ghost, "ghost"))
        self.agent_detail = self._label(body, "", fg=theme.MUTED, size=9)
        self.agent_detail.pack(anchor="w", padx=16)
        self.set_agent("waiting", "Waiting for Roblox")

        if join_url and on_pair is not None:
            row = tk.Frame(body, bg=theme.CRYPT)
            row.pack(fill="x", padx=16, pady=(8, 0))
            self._label(row, "Pairing code from the owner's Settings", fg=theme.MUTED, size=9).pack(anchor="w")
            self.code = tk.Entry(row, bg=theme.VOID, fg=theme.TEXT, insertbackground=theme.EMBER, relief="flat", highlightthickness=1, highlightbackground=theme.LINE, highlightcolor=theme.EMBER, font=(theme.FONT, 10))
            self.code.pack(fill="x", ipady=5, pady=(2, 6))
            self._button(row, "Connect agent", lambda: on_pair(self.code.get())).pack(anchor="w")
        if join_url and on_use_here is not None:
            self._button(body, "Use this computer as the server instead", on_use_here).pack(anchor="w", padx=16, pady=(10, 0))

        self._label(body, "Updates", fg=theme.EMBER_SOFT, size=10, bold=True).pack(anchor="w", padx=16, pady=(16, 0))
        self.update_label = self._label(body, "", size=10, bold=True)
        self.update_label.pack(anchor="w", padx=16, pady=(2, 0))
        self.update_detail = self._label(body, "", fg=theme.MUTED, size=9, wraplength=380, justify="left")
        self.update_detail.pack(anchor="w", padx=16)
        self.bar = tk.Canvas(body, height=8, bg=theme.VOID, highlightthickness=0)
        row = tk.Frame(body, bg=theme.CRYPT)
        row.pack(fill="x", padx=16, pady=(8, 0))
        self.check_button = self._button(row, "Check for updates", on_check)
        self.check_button.pack(side="left")
        self.install_button = self._button(row, "Restart to update", on_install, primary=True)

        self._label(body, "Log", fg=theme.MUTED, size=9).pack(anchor="w", padx=16, pady=(14, 0))
        self.log_box = tk.Text(body, height=5, bg=theme.VOID, fg=theme.TEXT, relief="flat", font=(theme.MONO, 9), state="disabled", wrap="word", highlightthickness=1, highlightbackground=theme.LINE)
        self.log_box.pack(fill="both", expand=True, padx=16, pady=(2, 8))
        for tone, color in theme.TONES.items():
            self.log_box.tag_configure(tone, foreground=color)
        footer = tk.Frame(body, bg=theme.CRYPT)
        footer.pack(fill="x", padx=16, pady=(0, 14))
        self._button(footer, "Open Nexus Connect", on_open, primary=True).pack(side="left")
        self._button(footer, "Quit", on_quit).pack(side="left", padx=8)

    def _label(self, parent, text="", fg=theme.TEXT, size=10, bold=False, **kw) -> tk.Label:
        return tk.Label(parent, text=text, bg=theme.CRYPT, fg=fg, font=(theme.FONT, size, "bold" if bold else "normal"), anchor="w", **kw)

    def _button(self, parent, text, command, primary=False) -> tk.Button:
        return tk.Button(
            parent, text=text, command=command, bg=theme.EMBER if primary else theme.PANEL, fg=theme.VOID if primary else theme.TEXT,
            activebackground=theme.EMBER_SOFT, activeforeground=theme.VOID, relief="flat", bd=0, padx=12, pady=7, cursor="hand2", font=(theme.FONT, 10, "bold"),
        )

    def _egg(self, streak: ClickStreak, egg: str) -> None:
        if streak.hit() and self.on_egg is not None:
            self.on_egg(egg)

    def set_agent(self, state: str, detail: str = "") -> None:
        text, color = AGENT_TEXT.get(state, (state, theme.MUTED))
        self.agent_label.configure(text=text, fg=color)
        self.agent_detail.configure(text=detail)

    def log(self, text: str, tone: str = "info") -> None:
        self.log_box.configure(state="normal")
        self.log_box.insert("end", text + "\n", tone if tone in theme.TONES else "info")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def set_update(self, snap: dict) -> None:
        state = snap.get("state", "idle")
        label = snap.get("label", "")
        color = theme.BLOOD if state == "error" else theme.ECTO if state in ("latest", "ready") else theme.CANDLE if state in ("checking", "available", "downloading", "installing", "restarting") else theme.MUTED
        self.update_label.configure(text=label or "Not checked yet", fg=color)
        detail = snap.get("error") or ""
        if not detail and snap.get("version") and state in ("available", "downloading", "ready"):
            detail = f"Version {snap['version']} (you have {snap.get('current')})"
        if not detail and state == "latest":
            detail = f"Version {snap.get('current')}"
        self.update_detail.configure(text=detail)
        if state == "downloading":
            self.bar.pack(fill="x", padx=16, pady=(6, 0), before=self.check_button.master)
            self.bar.update_idletasks()
            self.bar.delete("all")
            width = max(1, self.bar.winfo_width())
            self.bar.create_rectangle(0, 0, int(width * snap.get("progress", 0) / 100), 8, fill=theme.EMBER, width=0)
        else:
            self.bar.pack_forget()
        self.check_button.configure(state="normal" if snap.get("canCheck") else "disabled")
        if snap.get("canInstall"):
            if not self.install_button.winfo_ismapped():
                self.install_button.pack(side="left", padx=8)
        else:
            self.install_button.pack_forget()

    def show(self) -> None:
        self.window.deiconify()
        self.window.lift()
