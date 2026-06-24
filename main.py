#!/usr/bin/env python3
"""
🍅 Pomodoro Timer - 桌面番茄钟
A clean, minimal Pomodoro timer built with Python and Tkinter.
No external dependencies required.

Usage:
    python main.py

Features:
    - 25 min focus / 5 min short break / 15 min long break
    - Circular progress visualization
    - Session tracking with dot indicators
    - Sound notifications
    - Always-on-top mode
    - Keyboard shortcuts (Space = Start/Pause, R = Reset, S = Skip)
"""

import tkinter as tk
from tkinter import messagebox
import math

# Windows sound (built-in)
try:
    import winsound

    def play_sound():
        try:
            winsound.MessageBeep(winsound.MB_ICONASTERISK)
        except Exception:
            pass
except ImportError:
    def play_sound():
        pass

# ─── Constants ────────────────────────────────────────────────────────────────
WORK_MIN = 25
SHORT_BREAK_MIN = 5
LONG_BREAK_MIN = 15
SESSIONS_BEFORE_LONG_BREAK = 4

PHASE_WORK = "work"
PHASE_SHORT_BREAK = "short_break"
PHASE_LONG_BREAK = "long_break"

PHASE_LABELS = {
    PHASE_WORK: "专注",
    PHASE_SHORT_BREAK: "短休息",
    PHASE_LONG_BREAK: "长休息",
}

PHASE_COLORS = {
    PHASE_WORK: "#f38ba8",
    PHASE_SHORT_BREAK: "#a6e3a1",
    PHASE_LONG_BREAK: "#89b4fa",
}

# Catppuccin Mocha palette
BG = "#1e1e2e"
BG_LIGHT = "#313244"
FG = "#cdd6f4"
FG_DIM = "#6c7086"
FG_BRIGHT = "#ffffff"

# ─── Timer Logic ──────────────────────────────────────────────────────────────


class PomodoroTimer:
    """Manages Pomodoro timer state and transitions."""

    def __init__(self):
        self.work_duration = WORK_MIN * 60
        self.short_break_duration = SHORT_BREAK_MIN * 60
        self.long_break_duration = LONG_BREAK_MIN * 60
        self.reset()

    def reset(self):
        self.phase = PHASE_WORK
        self.time_remaining = self.work_duration
        self.total_time = self.work_duration
        self.is_running = False
        self.is_paused = False
        self.completed_sessions = 0
        self.current_session_in_cycle = 0

    def start(self):
        self.is_running = True
        self.is_paused = False

    def pause(self):
        self.is_paused = True

    def resume(self):
        self.is_paused = False

    def tick(self):
        """Decrement timer by 1 second. Returns True only when phase changes."""
        if not self.is_running or self.is_paused:
            return False
        self.time_remaining -= 1
        if self.time_remaining <= 0:
            self._advance_phase()
            return True
        return False

    def skip(self):
        """Skip to next phase."""
        self._advance_phase()
        return True

    def _advance_phase(self):
        if self.phase == PHASE_WORK:
            self.completed_sessions += 1
            self.current_session_in_cycle += 1
            if self.current_session_in_cycle >= SESSIONS_BEFORE_LONG_BREAK:
                self.phase = PHASE_LONG_BREAK
                self.current_session_in_cycle = 0
                self.time_remaining = self.long_break_duration
                self.total_time = self.long_break_duration
            else:
                self.phase = PHASE_SHORT_BREAK
                self.time_remaining = self.short_break_duration
                self.total_time = self.short_break_duration
        else:
            self.phase = PHASE_WORK
            self.time_remaining = self.work_duration
            self.total_time = self.work_duration

    @property
    def progress(self):
        """Return progress as float 0.0–1.0."""
        if self.total_time > 0:
            return 1.0 - (self.time_remaining / self.total_time)
        return 0.0

    @property
    def time_str(self):
        m = self.time_remaining // 60
        s = self.time_remaining % 60
        return f"{m:02d}:{s:02d}"

    @property
    def phase_label(self):
        return PHASE_LABELS[self.phase]

    @property
    def phase_color(self):
        return PHASE_COLORS[self.phase]


# ─── GUI Application ──────────────────────────────────────────────────────────


class PomodoroApp:
    WIDTH = 400
    HEIGHT = 520
    CANVAS_SIZE = 220
    ARC_RADIUS = 85

    def __init__(self):
        self.timer = PomodoroTimer()

        self.root = tk.Tk()
        self.root.title("番茄钟")
        self.root.configure(bg=BG)
        self.root.resizable(False, False)
        self._center_window()

        self.always_on_top = tk.BooleanVar(value=False)

        self._build_ui()
        self._bind_shortcuts()

        # Start the UI refresh loop
        self._tick()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _center_window(self):
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - self.WIDTH) // 2
        y = (sh - self.HEIGHT) // 2
        self.root.geometry(f"{self.WIDTH}x{self.HEIGHT}+{x}+{y}")

    # ─── UI Construction ──────────────────────────────────────────────────

    def _build_ui(self):
        main = tk.Frame(self.root, bg=BG)
        main.pack(fill=tk.BOTH, expand=True, padx=24, pady=20)

        # ── Phase label ──
        self.lbl_phase = tk.Label(
            main,
            text=self.timer.phase_label,
            font=("Segoe UI", 12, "bold"),
            fg=self.timer.phase_color,
            bg=BG,
        )
        self.lbl_phase.pack(pady=(0, 8))

        # ── Canvas (circular timer) ──
        self.canvas = tk.Canvas(
            main,
            width=self.CANVAS_SIZE,
            height=self.CANVAS_SIZE,
            bg=BG,
            highlightthickness=0,
        )
        self.canvas.pack()

        cx = self.CANVAS_SIZE // 2
        cy = self.CANVAS_SIZE // 2
        r = self.ARC_RADIUS

        # Background track
        self.canvas.create_oval(
            cx - r, cy - r, cx + r, cy + r,
            outline=BG_LIGHT, width=10,
        )

        # Progress arc (updated each tick)
        self.progress_arc = self.canvas.create_arc(
            cx - r, cy - r, cx + r, cy + r,
            start=90, extent=0,
            outline=self.timer.phase_color,
            width=10, style=tk.ARC,
        )

        # Center time text
        self.time_text = self.canvas.create_text(
            cx, cy - 8,
            text=self.timer.time_str,
            font=("Segoe UI", 44, "bold"),
            fill=FG,
        )

        # Small status label under time
        self.status_text = self.canvas.create_text(
            cx, cy + 38,
            text="就绪",
            font=("Segoe UI", 11),
            fill=FG_DIM,
        )

        # ── Session dots ──
        self.dots_frame = tk.Frame(main, bg=BG)
        self.dots_frame.pack(pady=(12, 4))

        self.session_dots = []
        for _ in range(SESSIONS_BEFORE_LONG_BREAK):
            dot = tk.Canvas(
                self.dots_frame, width=14, height=14,
                bg=BG, highlightthickness=0,
            )
            dot.pack(side=tk.LEFT, padx=5)
            dot.create_oval(2, 2, 12, 12, fill=BG_LIGHT, outline="")
            self.session_dots.append(dot)

        # ── Session count ──
        self.lbl_sessions = tk.Label(
            main,
            text="已完成: 0",
            font=("Segoe UI", 10),
            fg=FG_DIM,
            bg=BG,
        )
        self.lbl_sessions.pack(pady=(0, 16))

        # ── Buttons ──
        btn_frame = tk.Frame(main, bg=BG)
        btn_frame.pack(pady=(0, 12))

        self.btn_start = self._make_button(
            btn_frame, "▶  开始", self._toggle_start, "#a6e3a1"
        )
        self.btn_start.pack(side=tk.LEFT, padx=5)

        self.btn_reset = self._make_button(
            btn_frame, "↺  重置", self._reset, FG
        )
        self.btn_reset.pack(side=tk.LEFT, padx=5)

        self.btn_skip = self._make_button(
            btn_frame, "⏭  跳过", self._skip, FG
        )
        self.btn_skip.pack(side=tk.LEFT, padx=5)

        # ── Options ──
        self.cb_top = tk.Checkbutton(
            main,
            text="窗口置顶",
            variable=self.always_on_top,
            command=self._toggle_ontop,
            font=("Segoe UI", 9),
            fg=FG_DIM,
            bg=BG,
            selectcolor=BG,
            activebackground=BG,
            activeforeground=FG,
        )
        self.cb_top.pack()

    def _make_button(self, parent, text, command, fg_color=FG):
        return tk.Button(
            parent,
            text=text,
            command=command,
            font=("Segoe UI", 11),
            fg=fg_color,
            bg=BG_LIGHT,
            activebackground="#45475a",
            activeforeground=FG_BRIGHT,
            bd=0,
            padx=18,
            pady=8,
            cursor="hand2",
        )

    def _bind_shortcuts(self):
        self.root.bind("<space>", lambda e: self._toggle_start())
        self.root.bind("r", lambda e: self._reset())
        self.root.bind("s", lambda e: self._skip())

    # ─── Actions ──────────────────────────────────────────────────────────

    def _toggle_start(self):
        if not self.timer.is_running:
            self.timer.start()
            self.btn_start.config(text="⏸  暂停", fg="#f9e2af")
        elif self.timer.is_paused:
            self.timer.resume()
            self.btn_start.config(text="⏸  暂停", fg="#f9e2af")
        else:
            self.timer.pause()
            self.btn_start.config(text="▶  继续", fg="#a6e3a1")

    def _reset(self):
        was_running = self.timer.is_running
        self.timer.reset()
        self.btn_start.config(text="▶  开始", fg="#a6e3a1")
        self._refresh_ui()
        self._update_status("已重置")

    def _skip(self):
        if not self.timer.is_running:
            return
        self.timer.skip()
        play_sound()
        self._refresh_ui()
        self._show_notification()

    def _toggle_ontop(self):
        self.root.attributes("-topmost", self.always_on_top.get())

    # ─── Notification ─────────────────────────────────────────────────────

    def _show_notification(self):
        """Flash the taskbar and show a popup on phase change."""
        phase_label = self.timer.phase_label
        if self.timer.phase == PHASE_WORK:
            msg = "休息结束，该专注了！"
        elif self.timer.phase == PHASE_LONG_BREAK:
            msg = "太棒了！来一次长休息吧！"
        else:
            msg = "休息一下吧，你值得的 ☕"

        self.root.attributes("-topmost", True)
        self.root.attributes("-topmost", self.always_on_top.get())

        try:
            self.root.bell()
        except Exception:
            pass

        # Show popup after a brief delay so the user sees the state change
        self.root.after(300, lambda: self._popup_notification(msg))

    def _popup_notification(self, msg):
        try:
            messagebox.showinfo(
                f"{self.timer.phase_label}",
                msg,
                parent=self.root,
            )
        except Exception:
            pass

    # ─── UI Refresh ───────────────────────────────────────────────────────

    def _tick(self):
        """Called every ~200ms. Drives the timer and UI."""
        if self.timer.is_running and not self.timer.is_paused:
            phase_changed = self.timer.tick()
            if phase_changed:
                play_sound()
                self._show_notification()
            self._refresh_ui()

        self.root.after(200, self._tick)

    def _refresh_ui(self):
        """Redraw all dynamic elements from current timer state."""
        t = self.timer

        # Phase label
        self.lbl_phase.config(text=t.phase_label, fg=t.phase_color)

        # Center time
        self.canvas.itemconfig(self.time_text, text=t.time_str)

        # Progress arc
        self.canvas.itemconfig(
            self.progress_arc,
            extent=-360 * t.progress,
            outline=t.phase_color,
        )

        # Status
        if not t.is_running:
            status = "就绪"
        elif t.is_paused:
            status = "已暂停"
        elif t.phase == PHASE_WORK:
            status = "专注中..."
        else:
            status = "休息中..."
        self.canvas.itemconfig(self.status_text, text=status)

        # Session dots
        completed_in_cycle = t.completed_sessions % SESSIONS_BEFORE_LONG_BREAK
        for i, dot in enumerate(self.session_dots):
            dot.delete("all")
            fill = t.phase_color if i < completed_in_cycle else BG_LIGHT
            dot.create_oval(2, 2, 12, 12, fill=fill, outline="")

        # Session count
        self.lbl_sessions.config(text=f"已完成: {t.completed_sessions}")

        # Window title
        if t.is_running and not t.is_paused:
            self.root.title(f"{t.time_str} — {t.phase_label}")
        else:
            self.root.title("番茄钟")

    def _update_status(self, text):
        self.canvas.itemconfig(self.status_text, text=text)

    # ─── Lifecycle ────────────────────────────────────────────────────────

    def _on_close(self):
        if self.timer.is_running and not self.timer.is_paused:
            r = messagebox.askyesno(
                "计时中",
                "计时器还在运行，确定要退出吗？",
                parent=self.root,
            )
            if not r:
                return
        self.root.destroy()

    def run(self):
        self.root.mainloop()


# ─── Entry Point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app = PomodoroApp()
    app.run()
