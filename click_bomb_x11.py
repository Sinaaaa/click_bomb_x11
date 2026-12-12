#!/usr/bin/env python3
"""
Click Bomb X11 — dark mode, mouse+keyboard HH:MM:SS spinners.

Dependencies (Arch):
    sudo pacman -S --needed python tk xdotool
"""

import math
import subprocess
import sys
import time
import tkinter as tk
from tkinter import messagebox
from datetime import datetime

# ---------- Theme ----------
DARK_BG    = "#161616"
PANEL_BG   = "#202020"
FIELD_BG   = "#2a2a2a"
FIELD_FOCUS= "#353535"
FIELD_FG   = "#e8e8e8"
BORDER     = "#383838"
ACCENT     = "#ff3b30"
ACCENT_DIM = "#7a1a15"
TEXT_DIM   = "#9a9a9a"
BTN_BG     = "#2f2f2f"
BTN_ACTIVE = "#3d3d3d"
GREEN_BG   = "#2e7d32"
GREEN_ACT  = "#43a047"


# ---------- X11 helpers ----------
def run_cmd(args):
    return subprocess.run(args, capture_output=True, text=True, check=True)

def get_mouse_location():
    out = run_cmd(["xdotool", "getmouselocation", "--shell"]).stdout
    x = y = None
    for line in out.splitlines():
        if line.startswith("X="):
            x = int(line.split("=", 1)[1])
        elif line.startswith("Y="):
            y = int(line.split("=", 1)[1])
    if x is None or y is None:
        raise RuntimeError("Could not parse mouse location from xdotool")
    return x, y

def get_current_desktop():
    return int(run_cmd(["xdotool", "get_desktop"]).stdout.strip())

def fmt_hms(total_seconds):
    total_seconds = max(0, int(math.ceil(total_seconds)))
    return (f"{total_seconds // 3600:02d}:"
            f"{(total_seconds % 3600) // 60:02d}:"
            f"{total_seconds % 60:02d}")


# ---------- Mouse+keyboard spinner ----------
class Spinner(tk.Frame):
    """Two-digit number with auto-repeating up/down arrows and a typeable field."""
    REPEAT_MS = 200  # 5 ticks / second

    def __init__(self, parent, initial=0, maximum=59, on_change=None):
        super().__init__(parent, bg=PANEL_BG)
        self.maximum = maximum
        self.value = initial % (maximum + 1)
        self.on_change = on_change
        self._repeat_id = None

        self.up_btn = tk.Button(
            self, text="▲",
            bg=BTN_BG, fg=FIELD_FG,
            activebackground=BTN_ACTIVE, activeforeground=FIELD_FG,
            relief="flat", bd=0, highlightthickness=0,
            font=("Sans", 7), padx=0, pady=0, width=3,
            cursor="hand2", takefocus=0)
        self.up_btn.pack(fill="x")
        self.up_btn.bind("<ButtonPress-1>",   lambda e: self._start_repeat(+1))
        self.up_btn.bind("<ButtonRelease-1>", lambda e: self._stop_repeat())
        self.up_btn.bind("<Leave>",           lambda e: self._stop_repeat())

        self.var = tk.StringVar(value=f"{self.value:02d}")
        self.entry = tk.Entry(
            self, textvariable=self.var, width=3, justify="center",
            bg=FIELD_BG, fg=FIELD_FG, insertbackground=FIELD_FG,
            font=("Monospace", 16, "bold"),
            bd=0, highlightthickness=0, relief="flat",
            selectbackground=ACCENT_DIM, selectforeground="#ffffff")
        self.entry.pack(fill="x", ipady=4, ipadx=4)
        self.entry.bind("<FocusIn>",   self._on_focus_in)
        self.entry.bind("<FocusOut>",  self._on_commit)
        self.entry.bind("<Return>",    self._on_commit)
        self.entry.bind("<Up>",        self._on_up_key)
        self.entry.bind("<Down>",      self._on_down_key)
        self.var.trace_add("write", self._on_var_change)

        self.down_btn = tk.Button(
            self, text="▼",
            bg=BTN_BG, fg=FIELD_FG,
            activebackground=BTN_ACTIVE, activeforeground=FIELD_FG,
            relief="flat", bd=0, highlightthickness=0,
            font=("Sans", 7), padx=0, pady=0, width=3,
            cursor="hand2", takefocus=0)
        self.down_btn.pack(fill="x")
        self.down_btn.bind("<ButtonPress-1>",   lambda e: self._start_repeat(-1))
        self.down_btn.bind("<ButtonRelease-1>", lambda e: self._stop_repeat())
        self.down_btn.bind("<Leave>",           lambda e: self._stop_repeat())

    # ---------- repeat (long-press) ----------
    def _start_repeat(self, direction):
        self._do_step(direction)
        self._schedule_repeat(direction)

    def _schedule_repeat(self, direction):
        self._repeat_id = self.after(
            self.REPEAT_MS, lambda: self._repeat_tick(direction))

    def _repeat_tick(self, direction):
        self._repeat_id = None
        try:
            self._do_step(direction)
            self._schedule_repeat(direction)
        except tk.TclError:
            pass

    def _stop_repeat(self):
        if self._repeat_id is not None:
            try: self.after_cancel(self._repeat_id)
            except Exception: pass
            self._repeat_id = None

    def _do_step(self, direction):
        current = max(0, min(self.value, self.maximum))
        self.value = (current + direction) % (self.maximum + 1)
        self.var.set(f"{self.value:02d}")
        if self.on_change: self.on_change()

    # ---------- keyboard ----------
    def _on_focus_in(self, event=None):
        self.entry.select_range(0, "end")
        self.entry.configure(bg=FIELD_FOCUS)

    def _on_commit(self, event=None):
        self.value = max(0, min(self.value, self.maximum))
        self.var.set(f"{self.value:02d}")
        self.entry.configure(bg=FIELD_BG)
        if self.on_change: self.on_change()

    def _on_up_key(self, event):
        self._do_step(+1); return "break"

    def _on_down_key(self, event):
        self._do_step(-1); return "break"

    def _on_var_change(self, *args):
        txt = self.var.get()
        digits = "".join(c for c in txt if c.isdigit())
        if len(digits) > 2:
            digits = digits[-2:]
        if digits:
            value = min(int(digits), self.maximum)
            clamped = f"{value:d}"
        else:
            value = 0
            clamped = ""
        if clamped != txt:
            self.var.set(clamped)
            try: self.entry.icursor("end")
            except Exception: pass
        self.value = value

    def get(self):
        return max(0, min(self.value, self.maximum))


# ---------- Main app ----------
class ClickBombApp:
    def __init__(self, root):
        self.root = root
        root.title("Click Bomb X11")
        root.configure(bg=DARK_BG)
        root.resizable(False, False)

        self.mode = tk.StringVar(value="settime")
        self.saved_ws = self.saved_x = self.saved_y = None
        self.target_ts = None
        self._arm_tick_id = None
        self._tick_id = None
        self._fire_id = None

        self._build_settings_ui()
        self._build_armed_ui()
        self._update_mode()

    # ------------------------------------------------------------------
    # Settings view
    # ------------------------------------------------------------------
    def _build_settings_ui(self):
        self.settings_frame = tk.Frame(self.root, bg=DARK_BG, padx=14, pady=12)
        self.settings_frame.pack(fill="both", expand=True)

        tk.Label(self.settings_frame, text="Click Bomb X11",
                 bg=DARK_BG, fg=FIELD_FG,
                 font=("Sans", 16, "bold")).pack(pady=(0, 10))

        mode_panel = tk.Frame(self.settings_frame, bg=PANEL_BG,
                              highlightbackground=BORDER, highlightthickness=1,
                              padx=10, pady=6)
        mode_panel.pack(fill="x", pady=(0, 10))
        tk.Label(mode_panel, text="TIMER MODE", bg=PANEL_BG, fg=TEXT_DIM,
                 font=("Sans", 8, "bold")).pack(anchor="w", pady=(0, 2))
        for text, val in (("Countdown", "countdown"), ("Set time", "settime")):
            tk.Radiobutton(mode_panel, text=text, variable=self.mode, value=val,
                           bg=PANEL_BG, fg=FIELD_FG, selectcolor=FIELD_BG,
                           activebackground=PANEL_BG, activeforeground=ACCENT,
                           command=self._update_mode, highlightthickness=0, bd=0,
                           font=("Sans", 10)).pack(anchor="w")

        self.countdown_panel, self.cd_spinners = self._make_timer_panel(
            "COUNTDOWN (HH:MM:SS)", (0, 0, 10), hours_max=99, mode_key="countdown")

        now = datetime.now()
        self.settime_panel, self.st_spinners = self._make_timer_panel(
            "TARGET TIME (HH:MM:SS)", (now.hour, now.minute, 0),
            hours_max=23, mode_key="settime")

        self.arm_btn = tk.Button(
            self.settings_frame, text="ARM", command=self.arm,
            bg=ACCENT_DIM, fg="#ffffff",
            activebackground=ACCENT, activeforeground="#ffffff",
            relief="flat", bd=0, highlightthickness=0,
            font=("Sans", 14, "bold"), padx=10, pady=8, cursor="hand2")
        self.arm_btn.pack(fill="x", pady=(4, 10))

        status_row = tk.Frame(self.settings_frame, bg=DARK_BG)
        status_row.pack(fill="x")
        status_row.columnconfigure(0, weight=1)

        self.status_var = tk.StringVar(value="Set, then click ARM!")
        tk.Label(status_row, textvariable=self.status_var,
                 bg=DARK_BG, fg=TEXT_DIM, wraplength=280, justify="left",
                 anchor="w", font=("Sans", 9)).grid(row=0, column=0, sticky="ew")

        tk.Button(status_row, text="Exit", command=self.root.destroy,
                  bg=BTN_BG, fg=TEXT_DIM,
                  activebackground=ACCENT, activeforeground="#ffffff",
                  relief="flat", bd=0, highlightthickness=0,
                  font=("Sans", 8, "bold"), padx=6, pady=2,
                  cursor="hand2").grid(row=0, column=1, sticky="e", padx=(8, 0))

    def _make_timer_panel(self, title, init_hms, hours_max, mode_key):
        panel = tk.Frame(self.settings_frame, bg=PANEL_BG,
                         highlightbackground=BORDER, highlightcolor=BORDER,
                         highlightthickness=1, padx=10, pady=6)
        tk.Label(panel, text=title, bg=PANEL_BG, fg=TEXT_DIM,
                 font=("Sans", 8, "bold")).pack(anchor="w", pady=(0, 4))

        row = tk.Frame(panel, bg=PANEL_BG)
        row.pack()

        on_change = lambda: self._on_spin(mode_key)
        h, m, s = init_hms
        sp_h = Spinner(row, h, hours_max, on_change)
        sp_m = Spinner(row, m, 59, on_change)
        sp_s = Spinner(row, s, 59, on_change)

        sep_font = ("Monospace", 16, "bold")
        sp_h.pack(side="left")
        tk.Label(row, text=":", bg=PANEL_BG, fg=FIELD_FG,
                 font=sep_font).pack(side="left", padx=2)
        sp_m.pack(side="left")
        tk.Label(row, text=":", bg=PANEL_BG, fg=FIELD_FG,
                 font=sep_font).pack(side="left", padx=2)
        sp_s.pack(side="left")

        return panel, (sp_h, sp_m, sp_s)

    # ------------------------------------------------------------------
    # Armed view (content centered both axes)
    # ------------------------------------------------------------------
    def _build_armed_ui(self):
        self.armed_frame = tk.Frame(self.root, bg=DARK_BG)

        inner = tk.Frame(self.armed_frame, bg=DARK_BG)
        inner.place(relx=0.5, rely=0.5, anchor="center")

        self.armed_status = tk.Label(inner, text="ARMED",
                                     bg=DARK_BG, fg=ACCENT,
                                     font=("Sans", 14, "bold"))
        self.armed_status.pack()
        self.big_timer = tk.Label(inner, text="00:00:00",
                                  bg=DARK_BG, fg=ACCENT,
                                  font=("Monospace", 44, "bold"))
        self.big_timer.pack(pady=10)

        # Info row: [coords / status label] [Test button]
        self.armed_info_row = tk.Frame(inner, bg=DARK_BG)
        self.armed_info_row.pack()
        self.armed_info = tk.Label(self.armed_info_row, text="",
                                   bg=DARK_BG, fg=TEXT_DIM,
                                   font=("Sans", 9), justify="center",
                                   wraplength=340)
        self.armed_info.pack(side="left")

        self.test_btn = tk.Button(
            self.armed_info_row, text="Test", command=self.test_target,
            bg=GREEN_BG, fg="#ffffff",
            activebackground=GREEN_ACT, activeforeground="#ffffff",
            relief="flat", bd=0, highlightthickness=0,
            font=("Sans", 7, "bold"), padx=6, pady=1,
            cursor="hand2", takefocus=0)
        # Intentionally not packed yet — shown only once coords are captured.

        tk.Button(inner, text="✕  Cancel",
                  command=self.cancel_armed,
                  bg=BTN_BG, fg=TEXT_DIM,
                  activebackground=ACCENT, activeforeground="#ffffff",
                  relief="flat", bd=0, highlightthickness=0,
                  font=("Sans", 7), padx=6, pady=1,
                  cursor="hand2").pack(pady=(12, 0))

    # ------------------------------------------------------------------
    # Mode / spinner callbacks
    # ------------------------------------------------------------------
    def _on_spin(self, mode_key):
        if mode_key == "countdown":
            h, m, s = (sp.get() for sp in self.cd_spinners)
            self.status_var.set(f"Countdown set to {h:02d}:{m:02d}:{s:02d}")
        else:
            h, m, s = (sp.get() for sp in self.st_spinners)
            self.status_var.set(f"Target time set to {h:02d}:{m:02d}:{s:02d}")

    def _update_mode(self):
        self.countdown_panel.pack_forget()
        self.settime_panel.pack_forget()

        if self.mode.get() == "countdown":
            active = self.countdown_panel
        else:
            active = self.settime_panel
        active.configure(highlightbackground=ACCENT, highlightcolor=ACCENT)
        active.pack(fill="x", pady=(0, 10), before=self.arm_btn)
        self._fit_window()

    def _fit_window(self):
        self.root.update_idletasks()
        req_w = max(self.root.winfo_reqwidth(), 400)
        req_h = self.root.winfo_reqheight()
        self.root.geometry(f"{req_w}x{req_h}")

    # ------------------------------------------------------------------
    # Arm / cancel flow
    # ------------------------------------------------------------------
    def _clear_after_ids(self):
        for attr in ("_arm_tick_id", "_tick_id", "_fire_id"):
            tid = getattr(self, attr, None)
            if tid:
                try: self.root.after_cancel(tid)
                except Exception: pass
            setattr(self, attr, None)

    def arm(self):
        if self.mode.get() == "countdown":
            h, m, s = (sp.get() for sp in self.cd_spinners)
            if h == 0 and m == 0 and s == 0:
                messagebox.showerror("Click Bomb X11",
                                     "Countdown must be greater than zero.")
                return
        else:
            h, m, s = (sp.get() for sp in self.st_spinners)
            now = datetime.now()
            if now.replace(hour=h, minute=m, second=s, microsecond=0) <= now:
                messagebox.showerror(
                    "Click Bomb X11",
                    "Target time is in the past. Choose a future time.")
                return

        self.arm_btn.configure(state="disabled")
        self.armed_frame.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.armed_frame.lift()
        self.armed_status.config(text="POSITION MOUSE")
        self.armed_info.config(
            text="Move the cursor to the target workspace and position.")
        self.test_btn.pack_forget()
        self._arming_tick(3)

    def cancel_armed(self):
        self._clear_after_ids()
        self.armed_frame.place_forget()
        self.test_btn.pack_forget()
        self.arm_btn.configure(state="normal")
        self.big_timer.config(text="00:00:00")
        self.status_var.set("Set, then click ARM!")

    def _arming_tick(self, n):
        self.big_timer.config(text=fmt_hms(n))
        if n <= 0:
            self._arm_tick_id = None
            self._capture_and_schedule()
            return
        self._arm_tick_id = self.root.after(
            1000, lambda: self._arming_tick(n - 1))

    def _capture_and_schedule(self):
        try:
            self.saved_x, self.saved_y = get_mouse_location()
            self.saved_ws = get_current_desktop()

            if self.mode.get() == "countdown":
                h, m, s = (sp.get() for sp in self.cd_spinners)
                self.target_ts = time.time() + h * 3600 + m * 60 + s
            else:
                h, m, s = (sp.get() for sp in self.st_spinners)
                now = datetime.now()
                target_dt = now.replace(hour=h, minute=m, second=s, microsecond=0)
                if target_dt <= now:
                    raise ValueError("Target time has already passed.")
                self.target_ts = target_dt.timestamp()
        except Exception as exc:
            self._show_error(exc)
            return

        self.armed_status.config(text="ARMED")
        self.armed_info.config(
            text=f"Workspace {self.saved_ws} • ({self.saved_x}, {self.saved_y})")
        # Reveal the Test button now that there is something to test
        if not self.test_btn.winfo_manager():
            self.test_btn.pack(side="left", padx=(8, 0))

        remaining_ms = max(0, int((self.target_ts - time.time()) * 1000))
        self._update_display()
        self._fire_id = self.root.after(remaining_ms, self._final_sequence)

    def _update_display(self):
        remaining = self.target_ts - time.time()
        self.big_timer.config(text=fmt_hms(max(0, remaining)))
        if remaining > 0:
            self._tick_id = self.root.after(100, self._update_display)
        else:
            self._tick_id = None

    # ------------------------------------------------------------------
    # Test (preview without clicking)
    # ------------------------------------------------------------------
    def test_target(self):
        """Jump to the saved workspace + coords without clicking."""
        if self.saved_ws is None or self.saved_x is None:
            return
        try:
            run_cmd(["xdotool", "set_desktop", str(self.saved_ws)])
            run_cmd(["xdotool", "mousemove",
                     str(self.saved_x), str(self.saved_y)])
        except Exception as exc:
            self._show_error(exc)

    # ------------------------------------------------------------------
    # Final sequence
    # ------------------------------------------------------------------
    def _final_sequence(self):
        try:
            self.root.withdraw()
            run_cmd(["xdotool", "set_desktop", str(self.saved_ws)])
            self.root.after(1000, self._move_mouse)
        except Exception as exc:
            self._show_error(exc)

    def _move_mouse(self):
        try:
            run_cmd(["xdotool", "mousemove", str(self.saved_x), str(self.saved_y)])
            self.root.after(1000, self._click)
        except Exception as exc:
            self._show_error(exc)

    def _click(self):
        try:
            run_cmd(["xdotool", "click", "1"])
            self.root.after(300, self.root.destroy)
        except Exception as exc:
            self._show_error(exc)

    # ------------------------------------------------------------------
    # Error handling
    # ------------------------------------------------------------------
    def _show_error(self, exc):
        self._clear_after_ids()
        try: self.root.deiconify()
        except Exception: pass
        self.armed_frame.place_forget()
        self.test_btn.pack_forget()
        self.arm_btn.configure(state="normal")
        self.big_timer.config(text="00:00:00")
        self.status_var.set(f"Error: {exc}")
        messagebox.showerror("Click Bomb X11", str(exc))


# ---------- Entry point ----------
def main():
    try:
        subprocess.run(["xdotool", "--version"],
                       capture_output=True, check=True, text=True)
    except Exception:
        tmp = tk.Tk(); tmp.withdraw()
        messagebox.showerror(
            "Click Bomb X11",
            "xdotool is required but was not found.\n\n"
            "Install it with:\n    sudo pacman -S xdotool")
        tmp.destroy(); sys.exit(1)

    root = tk.Tk()
    ClickBombApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
