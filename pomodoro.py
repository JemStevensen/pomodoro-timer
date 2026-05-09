import tkinter as tk
from tkinter import messagebox
import time
import threading
import winsound
import json
import os
import math
import random
from datetime import datetime

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pomodoro_config.json")

DEFAULT_CONFIG = {
    "work_min": 25,
    "short_break_min": 5,
    "long_break_min": 15,
    "long_break_interval": 4,
    "daily_goal": 8,
    "always_on_top": True,
    "theme": "cyber"
}

THEMES = {
    "cyber": {
        "bg": "#06060d",
        "card": "#0d0d1a",
        "card_border": "#1a1a35",
        "fg": "#c8c8d8",
        "fg_dim": "#5a5a78",
        "accent_work": "#00e5ff",
        "accent_break": "#b347ea",
        "accent_danger": "#ff2d78",
        "accent_work_dim": "#004a52",
        "accent_break_dim": "#3a1550",
        "btn_bg": "#111122",
        "btn_fg": "#c8c8d8",
        "btn_hover_bg": "#1a1a38",
        "btn_active_bg": "#002a35",
        "btn_active_fg": "#00e5ff",
        "progress_bg": "#12122a",
        "progress_fg": "#00e5ff",
        "stat_bg": "#0d0d1a",
        "border": "#1a1a35",
        "grid_dot": "#111125",
        "scan_line": "#80f0ff",
        "particle": "#00e5ff",
        "timer_text": "#e8e8f0",
        "state_dot_work": "#00e5ff",
        "state_dot_break": "#b347ea",
    },
    "light": {
        "bg": "#f0f2f5",
        "card": "#ffffff",
        "card_border": "#e0e0e0",
        "fg": "#333344",
        "fg_dim": "#888899",
        "accent_work": "#0088cc",
        "accent_break": "#7c3aed",
        "accent_danger": "#e11d48",
        "accent_work_dim": "#cce8f5",
        "accent_break_dim": "#e8d5f5",
        "btn_bg": "#e8e8f0",
        "btn_fg": "#333344",
        "btn_hover_bg": "#dddde8",
        "btn_active_bg": "#0088cc",
        "btn_active_fg": "#ffffff",
        "progress_bg": "#e5e5e5",
        "progress_fg": "#0088cc",
        "stat_bg": "#ffffff",
        "border": "#e0e0e0",
        "grid_dot": "#e5e5ea",
        "scan_line": "#66ccff",
        "particle": "#0088cc",
        "timer_text": "#1a1a2e",
        "state_dot_work": "#0088cc",
        "state_dot_break": "#7c3aed",
    }
}


class PomodoroTimer:
    def __init__(self):
        self.config = self.load_config()
        self.theme = THEMES.get(self.config.get("theme", "cyber"), THEMES["cyber"])

        self.root = tk.Tk()
        self.root.title("Pomodoro")
        self.root.configure(bg=self.theme["bg"])
        self.root.resizable(False, False)

        self.setup_window_position()
        self.setup_always_on_top()

        self.state = "idle"
        self.is_running = False
        self.is_paused = False
        self.remaining = 0
        self.work_sessions = 0
        self.daily_data = self.load_daily_data()

        self.timer_thread = None
        self._anim_id = None
        self._pulse_phase = 0.0
        self._scan_angle = 0.0
        self._particles = []
        self._anim_frame = 0

        self.setup_ui()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        self.update_stats_display()
        self._init_particles()

    # ── config ──────────────────────────────────────────

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    return {**DEFAULT_CONFIG, **json.load(f)}
            except:
                pass
        return dict(DEFAULT_CONFIG)

    def save_config(self):
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(self.config, f, ensure_ascii=False, indent=2)

    def load_daily_data(self):
        data_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pomodoro_data.json")
        if os.path.exists(data_file):
            try:
                with open(data_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    today = datetime.now().strftime("%Y-%m-%d")
                    if data.get("date") == today:
                        return data
            except:
                pass
        return {"date": datetime.now().strftime("%Y-%m-%d"), "sessions": 0, "total_minutes": 0}

    def save_daily_data(self):
        data_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pomodoro_data.json")
        with open(data_file, "w", encoding="utf-8") as f:
            json.dump(self.daily_data, f, ensure_ascii=False, indent=2)

    # ── window ──────────────────────────────────────────

    def setup_window_position(self):
        w, h = 410, 580
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = sw - w - 30
        y = (sh - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def setup_always_on_top(self):
        self.root.attributes("-topmost", self.config.get("always_on_top", True))

    # ── UI setup ────────────────────────────────────────

    def setup_ui(self):
        t = self.theme
        self.root.configure(bg=t["bg"])

        main = tk.Frame(self.root, bg=t["bg"])
        main.pack(fill=tk.BOTH, expand=True, padx=18, pady=12)

        # ── title bar ──
        title_f = tk.Frame(main, bg=t["bg"])
        title_f.pack(fill=tk.X, pady=(0, 8))

        logo_frame = tk.Frame(title_f, bg=t["bg"])
        logo_frame.pack(side=tk.LEFT)

        tk.Label(logo_frame, text="◈", font=("Segoe UI", 14),
                 bg=t["bg"], fg=t["accent_work"]).pack(side=tk.LEFT, padx=(0, 4))
        tk.Label(logo_frame, text="番茄钟", font=("Microsoft YaHei", 16, "bold"),
                 bg=t["bg"], fg=t["fg"]).pack(side=tk.LEFT)
        tk.Label(logo_frame, text="CYBER", font=("Consolas", 7),
                 bg=t["bg"], fg=t["accent_work"]).pack(side=tk.LEFT, padx=(4, 0), pady=(6, 0))

        # theme toggle
        is_dark = self.config.get("theme", "cyber") == "cyber"
        theme_icon = "☀" if is_dark else "☽"
        theme_btn = tk.Label(title_f, text=theme_icon, font=("Segoe UI", 13),
                            bg=t["bg"], fg=t["fg_dim"], cursor="hand2")
        theme_btn.pack(side=tk.RIGHT)
        theme_btn.bind("<Button-1>", lambda e: self.toggle_theme())

        # ── timer card ──
        self.timer_card = tk.Frame(main, bg=t["card"], bd=0,
                                    highlightthickness=1, highlightbackground=t["card_border"])
        self.timer_card.pack(fill=tk.X, pady=4)

        # state indicator
        state_f = tk.Frame(self.timer_card, bg=t["card"])
        state_f.pack(pady=(14, 0))
        self.state_dot = tk.Canvas(state_f, width=8, height=8, bg=t["card"], highlightthickness=0)
        self.state_dot.pack(side=tk.LEFT, padx=(0, 6))
        self.state_label = tk.Label(state_f, text="准备开始", font=("Microsoft YaHei", 9),
                                     bg=t["card"], fg=t["fg_dim"])
        self.state_label.pack(side=tk.LEFT)
        self._draw_state_dot()

        # timer canvas
        self.canvas_w, self.canvas_h = 280, 210
        self.canvas = tk.Canvas(self.timer_card, width=self.canvas_w, height=self.canvas_h,
                                bg=t["card"], highlightthickness=0)
        self.canvas.pack(pady=(4, 0))

        self.cx, self.cy = self.canvas_w // 2, self.canvas_h // 2 - 6

        self._draw_background_grid()
        self._draw_corner_accents()
        self.draw_progress_ring(0)
        self.timer_text = self.canvas.create_text(
            self.cx, self.cy, text="25:00",
            font=("Consolas", 44, "bold"), fill=t["timer_text"]
        )

        # ── control buttons ──
        btn_f = tk.Frame(main, bg=t["bg"])
        btn_f.pack(fill=tk.X, pady=(10, 2))

        self.start_btn = self._make_btn(btn_f, "▶  开始", self.toggle_timer, accent=True)
        self.start_btn.pack(side=tk.LEFT, expand=True, padx=3)

        self.reset_btn = self._make_btn(btn_f, "■  重置", self.reset_timer)
        self.reset_btn.pack(side=tk.LEFT, expand=True, padx=3)

        self.skip_btn = self._make_btn(btn_f, "⏭  跳过", self.skip_phase)
        self.skip_btn.pack(side=tk.LEFT, expand=True, padx=3)

        # ── quick mode buttons ──
        qf = tk.Frame(main, bg=t["bg"])
        qf.pack(fill=tk.X, pady=2)

        self._make_btn(qf, "⚡ 工作", lambda: self.quick_start("work"),
                       small=True).pack(side=tk.LEFT, expand=True, padx=2)
        self._make_btn(qf, "☕ 短休", lambda: self.quick_start("short_break"),
                       small=True).pack(side=tk.LEFT, expand=True, padx=2)
        self._make_btn(qf, "🌙 长休", lambda: self.quick_start("long_break"),
                       small=True).pack(side=tk.LEFT, expand=True, padx=2)

        # ── stats card ──
        stat_f = tk.Frame(main, bg=t["stat_bg"], bd=0,
                          highlightthickness=1, highlightbackground=t["card_border"])
        stat_f.pack(fill=tk.X, pady=8, ipady=8)

        self.session_label = tk.Label(stat_f, text="", font=("Microsoft YaHei", 9),
                                       bg=t["stat_bg"], fg=t["fg"])
        self.session_label.pack(pady=(6, 4))

        self.progress_bar_f = tk.Frame(stat_f, bg=t["stat_bg"])
        self.progress_bar_f.pack(fill=tk.X, padx=20, pady=(2, 6))

        goal = self.config["daily_goal"]
        self.progress_bars = []
        for i in range(goal):
            bar = tk.Canvas(self.progress_bar_f, width=22, height=6,
                           bg=t["stat_bg"], highlightthickness=0)
            bar.pack(side=tk.LEFT, padx=2)
            self.progress_bars.append(bar)

        # ── settings ──
        set_f = tk.Frame(main, bg=t["bg"])
        set_f.pack(fill=tk.X, pady=(4, 0))
        set_btn = tk.Label(set_f, text="⚙  设置", font=("Microsoft YaHei", 9),
                          bg=t["bg"], fg=t["fg_dim"], cursor="hand2")
        set_btn.pack()
        set_btn.bind("<Button-1>", lambda e: self.open_settings())

        # keyboard shortcuts
        self.root.bind("<space>", lambda e: self.toggle_timer())
        self.root.bind("<Escape>", lambda e: self.reset_timer())
        self.root.bind("<r>", lambda e: self.reset_timer())

    def _make_btn(self, parent, text, command, accent=False, small=False):
        t = self.theme
        font = ("Microsoft YaHei", 9 if small else 10)
        pad = {"padx": 10, "pady": 5 if small else 7}

        btn = tk.Button(parent, text=text, command=command, font=font,
                       bg=t["btn_active_bg"] if accent else t["btn_bg"],
                       fg=t["btn_active_fg"] if accent else t["btn_fg"],
                       relief=tk.FLAT, bd=0, cursor="hand2",
                       activebackground=t["btn_hover_bg"],
                       activeforeground=t["btn_active_fg"] if accent else t["btn_fg"],
                       **pad)
        if accent:
            btn._accent = True
        else:
            btn._accent = False

        def on_enter(e):
            b = e.widget
            b.configure(bg=t["btn_hover_bg"],
                       fg=t["btn_active_fg"] if getattr(b, "_accent", False) else t["fg"])

        def on_leave(e):
            b = e.widget
            b.configure(bg=t["btn_active_bg"] if getattr(b, "_accent", False) else t["btn_bg"],
                       fg=t["btn_active_fg"] if getattr(b, "_accent", False) else t["btn_fg"])

        btn.bind("<Enter>", on_enter)
        btn.bind("<Leave>", on_leave)
        return btn

    # ── drawing ─────────────────────────────────────────

    def _draw_background_grid(self):
        t = self.theme
        step = 20
        self.canvas.delete("grid")
        for x in range(0, self.canvas_w + 1, step):
            self.canvas.create_line(x, 0, x, self.canvas_h,
                                    fill=t["grid_dot"], width=1, tags="grid")
        for y in range(0, self.canvas_h + 1, step):
            self.canvas.create_line(0, y, self.canvas_w, y,
                                    fill=t["grid_dot"], width=1, tags="grid")

    def _draw_corner_accents(self):
        t = self.theme
        self.canvas.delete("corner")
        m = 14     # margin from edge
        L = 16     # line length
        color = t["card_border"]

        corners = [
            (m, m, 1, 1),                          # top-left
            (self.canvas_w - m, m, -1, 1),          # top-right
            (m, self.canvas_h - m, 1, -1),          # bottom-left
            (self.canvas_w - m, self.canvas_h - m, -1, -1),  # bottom-right
        ]
        for cx, cy, dx, dy in corners:
            self.canvas.create_line(cx, cy, cx + L * dx, cy, fill=color, width=1, tags="corner")
            self.canvas.create_line(cx, cy, cx, cy + L * dy, fill=color, width=1, tags="corner")

    def _get_accent_color(self):
        t = self.theme
        if self.state in ("short_break", "long_break"):
            return t["accent_break"]
        return t["accent_work"]

    def _get_accent_dim(self):
        t = self.theme
        if self.state in ("short_break", "long_break"):
            return t["accent_break_dim"]
        return t["accent_work_dim"]

    def draw_progress_ring(self, percentage):
        t = self.theme
        self.canvas.delete("ring")
        cx, cy, r = self.cx, self.cy, 76

        accent = self._get_accent_color()
        accent_dim = self._get_accent_dim()

        # background track
        self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r,
                                outline=t["progress_bg"], width=8,
                                tags="ring")

        if percentage > 0:
            ext = 360 * percentage / 100
            # outer glow layer
            self.canvas.create_arc(cx - r, cy - r, cx + r, cy + r,
                                   start=90, extent=-ext,
                                   outline=accent_dim, width=12,
                                   style=tk.ARC, tags="ring")
            # main ring
            self.canvas.create_arc(cx - r, cy - r, cx + r, cy + r,
                                   start=90, extent=-ext,
                                   outline=accent, width=5,
                                   style=tk.ARC, tags="ring")
            # inner bright highlight
            inner_r = r - 3
            self.canvas.create_arc(cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r,
                                   start=90, extent=-ext,
                                   outline=accent, width=1,
                                   style=tk.ARC, tags="ring")

    def _draw_scan_line(self):
        t = self.theme
        self.canvas.delete("scan")
        cx, cy, r = self.cx, self.cy, 76
        angle_rad = math.radians(self._scan_angle)
        sx = cx + r * math.cos(angle_rad)
        sy = cy - r * math.sin(angle_rad)
        self.canvas.create_oval(sx - 2, sy - 2, sx + 2, sy + 2,
                                fill=t["scan_line"], outline="", tags="scan")

    def _init_particles(self):
        self._particles = []
        for _ in range(8):
            self._particles.append({
                "x": random.randint(20, self.canvas_w - 20),
                "y": random.randint(0, self.canvas_h),
                "speed": random.uniform(0.3, 1.0),
                "len": random.randint(3, 10),
                "alpha": random.randint(30, 80),
            })

    def _update_particles(self):
        t = self.theme
        self.canvas.delete("particle")
        color = self._get_accent_color()

        for p in self._particles:
            p["y"] += p["speed"]
            if p["y"] > self.canvas_h + p["len"]:
                p["y"] = -p["len"]
                p["x"] = random.randint(20, self.canvas_w - 20)
                p["speed"] = random.uniform(0.3, 1.0)

            y1 = p["y"]
            y0 = max(0, y1 - p["len"])
            # gradient: brighter at head
            self.canvas.create_line(p["x"], y0, p["x"], y1,
                                    fill=color, width=1, tags="particle")

    # ── animation loop ──────────────────────────────────

    def _start_animations(self):
        self._anim_frame = 0
        self._animate()

    def _animate(self):
        if not self.is_running:
            self._anim_id = None
            return

        self._anim_frame += 1

        # scan line rotates at ~30 deg/s
        self._scan_angle = (self._scan_angle + 1.5) % 360
        self._draw_scan_line()

        # particles
        self._update_particles()

        # pulse: oscillate timer text brightness
        self._pulse_phase += 0.06
        pulse = 0.75 + 0.25 * math.sin(self._pulse_phase)
        t = self.theme
        if self.state in ("short_break", "long_break"):
            r = int(179 * pulse)
            g = int(71 * pulse)
            b = int(234 * pulse)
        else:
            r = int(0 * pulse)
            g = int(229 * pulse)
            b = int(255 * pulse)
        r = max(0, min(255, r))
        g = max(0, min(255, g))
        b = max(0, min(255, b))
        pulse_color = f"#{r:02x}{g:02x}{b:02x}"
        self.canvas.itemconfig(self.timer_text, fill=pulse_color)

        self._anim_id = self.root.after(50, self._animate)

    def _stop_animations(self):
        if self._anim_id:
            self.root.after_cancel(self._anim_id)
            self._anim_id = None
        self.canvas.delete("scan")
        self.canvas.delete("particle")
        t = self.theme
        self.canvas.itemconfig(self.timer_text, fill=t["timer_text"])

    # ── state dot ───────────────────────────────────────

    def _draw_state_dot(self):
        t = self.theme
        self.state_dot.delete("dot")
        color = t["fg_dim"]
        glow_color = t["fg_dim"]
        if self.state == "work":
            color = t["state_dot_work"]
            glow_color = t["state_dot_work"]
        elif self.state in ("short_break", "long_break"):
            color = t["state_dot_break"]
            glow_color = t["state_dot_break"]

        # glow
        self.state_dot.create_oval(0, 0, 8, 8, fill=glow_color, outline="", tags="dot")
        # center
        self.state_dot.create_oval(2, 2, 6, 6, fill="#ffffff", outline="", tags="dot")

    # ── timer control ───────────────────────────────────

    def update_timer_display(self):
        mins = self.remaining // 60
        secs = self.remaining % 60
        self.canvas.itemconfig(self.timer_text, text=f"{mins:02d}:{secs:02d}")

        if self.state == "work":
            total = self.config["work_min"] * 60
        elif self.state == "short_break":
            total = self.config["short_break_min"] * 60
        elif self.state == "long_break":
            total = self.config["long_break_min"] * 60
        else:
            total = 1

        pct = max(0, (total - self.remaining) / total * 100) if total else 0
        self.draw_progress_ring(pct)

    def update_stats_display(self):
        t = self.theme
        sessions = self.daily_data.get("sessions", 0)
        goal = self.config["daily_goal"]
        self.session_label.config(text=f"今日进度  {sessions} / {goal}  番茄")

        # rebuild bars if goal changed
        if len(self.progress_bars) != goal:
            for bar in self.progress_bars:
                bar.destroy()
            self.progress_bars.clear()
            for i in range(goal):
                bar = tk.Canvas(self.progress_bar_f, width=22, height=6,
                               bg=t["stat_bg"], highlightthickness=0)
                bar.pack(side=tk.LEFT, padx=2)
                self.progress_bars.append(bar)

        for i, bar in enumerate(self.progress_bars):
            bar.delete("seg")
            w, h = 22, 6
            if i < sessions:
                bar.create_rectangle(0, 0, w, h, fill=t["progress_fg"],
                                    outline="", tags="seg")
            else:
                bar.create_rectangle(0, 0, w, h, fill=t["progress_bg"],
                                    outline=t["border"], width=1, tags="seg")

    def toggle_timer(self):
        if not self.is_running:
            if self.state == "idle":
                self.start_work()
            else:
                self.resume_timer()
        else:
            self.pause_timer()

    def start_work(self):
        self.state = "work"
        self.remaining = self.config["work_min"] * 60
        self.state_label.config(text="工作中", fg=self.theme["accent_work"])
        self._draw_state_dot()
        self.start_timer()

    def start_break(self, long=False):
        self.state = "long_break" if long else "short_break"
        mins = self.config["long_break_min"] if long else self.config["short_break_min"]
        self.remaining = mins * 60
        self.state_label.config(text="长休息" if long else "短休息",
                               fg=self.theme["accent_break"])
        self._draw_state_dot()
        self.start_timer()

    def quick_start(self, mode):
        if self.is_running:
            return
        if mode == "work":
            self.state = "work"
            self.remaining = self.config["work_min"] * 60
            self.state_label.config(text="工作中", fg=self.theme["accent_work"])
        elif mode == "short_break":
            self.state = "short_break"
            self.remaining = self.config["short_break_min"] * 60
            self.state_label.config(text="短休息", fg=self.theme["accent_break"])
        elif mode == "long_break":
            self.state = "long_break"
            self.remaining = self.config["long_break_min"] * 60
            self.state_label.config(text="长休息", fg=self.theme["accent_break"])
        self._draw_state_dot()
        self.start_timer()

    def start_timer(self):
        self.is_running = True
        self.is_paused = False
        self.start_btn.config(text="⏸  暂停")
        self.update_timer_display()
        self._start_animations()
        self.timer_thread = threading.Thread(target=self.timer_loop, daemon=True)
        self.timer_thread.start()

    def pause_timer(self):
        self.is_paused = True
        self.is_running = False
        self._stop_animations()
        self.start_btn.config(text="▶  继续")

    def resume_timer(self):
        self.is_paused = False
        self.is_running = True
        self.start_btn.config(text="⏸  暂停")
        self._start_animations()
        self.timer_thread = threading.Thread(target=self.timer_loop, daemon=True)
        self.timer_thread.start()

    def reset_timer(self):
        self.is_running = False
        self.is_paused = False
        self._stop_animations()
        self.state = "idle"
        self.remaining = self.config["work_min"] * 60
        self.state_label.config(text="准备开始", fg=self.theme["fg_dim"])
        self._draw_state_dot()
        self.start_btn.config(text="▶  开始")
        self.update_timer_display()

    def skip_phase(self):
        if self.state == "idle":
            return
        self.is_running = False
        self.is_paused = False
        self._stop_animations()
        self.handle_completion(skipped=True)

    def timer_loop(self):
        while self.is_running and self.remaining > 0:
            time.sleep(0.5)
            if not self.is_running:
                break
            self.remaining -= 1
            self.root.after(0, self.update_timer_display)

        if self.is_running and self.remaining <= 0:
            self.root.after(0, self.handle_completion)

    def handle_completion(self, skipped=False):
        self.is_running = False
        self.is_paused = False
        self._stop_animations()

        if self.state == "work" and not skipped:
            self.work_sessions += 1
            self.daily_data["sessions"] = self.daily_data.get("sessions", 0) + 1
            self.daily_data["total_minutes"] = self.daily_data.get("total_minutes", 0) + self.config["work_min"]
            self.save_daily_data()
            self.update_stats_display()
            self.notify("Work Complete",
                       f"Tomato #{self.daily_data['sessions']} done! Take a break~")

            interval = self.config["long_break_interval"]
            if self.work_sessions % interval == 0:
                self.state = "long_break"
                self.remaining = self.config["long_break_min"] * 60
                self.state_label.config(text="长休息", fg=self.theme["accent_break"])
            else:
                self.state = "short_break"
                self.remaining = self.config["short_break_min"] * 60
                self.state_label.config(text="短休息", fg=self.theme["accent_break"])
            self._draw_state_dot()
            self.start_btn.config(text="⏸  暂停")
            self.start_timer()

        elif self.state in ("short_break", "long_break") and not skipped:
            self.notify("Break Over", "Time to focus!")
            self.state = "idle"
            self.state_label.config(text="准备开始", fg=self.theme["fg_dim"])
            self._draw_state_dot()
            self.remaining = self.config["work_min"] * 60
            self.start_btn.config(text="▶  开始")
            self.update_timer_display()
        else:
            self.state = "idle"
            self.state_label.config(text="准备开始", fg=self.theme["fg_dim"])
            self._draw_state_dot()
            self.remaining = self.config["work_min"] * 60
            self.start_btn.config(text="▶  开始")
            self.update_timer_display()

    # ── notifications ───────────────────────────────────

    def notify(self, title, message):
        self.play_sound()
        try:
            from plyer import notification
            notification.notify(title=title, message=message, timeout=5)
        except:
            try:
                import ctypes
                ctypes.windll.user32.MessageBoxW(0, message, title, 0x40 | 0x1000)
            except:
                self.root.after(0, lambda: messagebox.showinfo(title, message))

    def play_sound(self):
        try:
            winsound.Beep(880, 150)
            winsound.Beep(1100, 150)
            winsound.Beep(1320, 250)
        except:
            pass

    # ── settings window ─────────────────────────────────

    def open_settings(self):
        t = self.theme
        win = tk.Toplevel(self.root)
        win.title("Settings")
        win.configure(bg=t["bg"])
        win.resizable(False, False)
        win.attributes("-topmost", True)
        win.grab_set()

        px = self.root.winfo_x()
        py = self.root.winfo_y()
        win.geometry(f"350x370+{px+30}+{py+30}")

        # header
        hf = tk.Frame(win, bg=t["bg"])
        hf.pack(fill=tk.X, padx=20, pady=(15, 10))
        tk.Label(hf, text="⚙  设置", font=("Microsoft YaHei", 14, "bold"),
                bg=t["bg"], fg=t["fg"]).pack(side=tk.LEFT)

        fields = [
            ("工作时间 (分钟)", "work_min"),
            ("短休息 (分钟)", "short_break_min"),
            ("长休息 (分钟)", "long_break_min"),
            ("长休息间隔 (个)", "long_break_interval"),
            ("每日目标 (个)", "daily_goal"),
        ]

        entries = {}
        for label, key in fields:
            f = tk.Frame(win, bg=t["bg"])
            f.pack(fill=tk.X, padx=24, pady=4)
            tk.Label(f, text=label, font=("Microsoft YaHei", 9),
                    bg=t["bg"], fg=t["fg"]).pack(side=tk.LEFT)
            e = tk.Entry(f, width=6, font=("Consolas", 11), justify=tk.CENTER,
                        bg=t["card"], fg=t["timer_text"],
                        relief=tk.FLAT, bd=0,
                        insertbackground=t["accent_work"])
            e.insert(0, str(self.config[key]))
            e.pack(side=tk.RIGHT, ipady=3)
            entries[key] = e

        # always on top
        top_f = tk.Frame(win, bg=t["bg"])
        top_f.pack(fill=tk.X, padx=24, pady=8)
        top_var = tk.BooleanVar(value=self.config.get("always_on_top", True))
        tk.Label(top_f, text="窗口置顶", font=("Microsoft YaHei", 9),
                bg=t["bg"], fg=t["fg"]).pack(side=tk.LEFT)
        cb = tk.Checkbutton(top_f, variable=top_var, bg=t["bg"],
                           activebackground=t["bg"],
                           fg=t["fg"], selectcolor=t["bg"])
        cb.pack(side=tk.RIGHT)

        def save_settings():
            try:
                for key, e in entries.items():
                    val = int(e.get())
                    if key in ("work_min", "short_break_min", "long_break_min") and val < 1:
                        raise ValueError("Minimum 1 minute")
                    if key in ("daily_goal", "long_break_interval") and val < 1:
                        raise ValueError("Minimum 1")
                    self.config[key] = val
                self.config["always_on_top"] = top_var.get()
                self.save_config()
                self.setup_always_on_top()
                self.reset_timer()
                self.update_stats_display()
                win.destroy()
            except ValueError as e:
                messagebox.showerror("Error", str(e))

        tk.Button(win, text="保存设置", command=save_settings,
                 font=("Microsoft YaHei", 10),
                 bg=t["accent_work"], fg="#0a0a15",
                 relief=tk.FLAT, cursor="hand2",
                 activebackground=t["accent_work"],
                 padx=24, pady=6).pack(pady=16)

    # ── theme toggle ────────────────────────────────────

    def toggle_theme(self):
        self._stop_animations()
        self.config["theme"] = "light" if self.config.get("theme", "cyber") == "cyber" else "cyber"
        self.theme = THEMES[self.config["theme"]]
        self.save_config()
        self.root.destroy()
        self.__init__()
        self.root.mainloop()

    # ── window close ────────────────────────────────────

    def on_close(self):
        self._stop_animations()
        if self.is_running:
            if not messagebox.askyesno("确认", "计时器正在运行，确定要退出吗？"):
                return
        self.root.destroy()

    def protocol(self, cmd, cb):
        self.root.protocol(cmd, cb)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = PomodoroTimer()
    app.run()
