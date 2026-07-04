"""
Typing Speed Test — Desktop Application
========================================
Developed by  : Param Sangani
Built with    : Python 3, CustomTkinter
Version       : 2.0
Description   : A feature-rich typing trainer with multiple difficulty levels,
                time-limit selection, free-flow typing, per-category leaderboards,
                and real-time WPM / accuracy tracking.
"""

import customtkinter as ctk
import time
import json
import os
import random
from datetime import datetime

# ── Theme ─────────────────────────────────────────────────────────────────────
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

# ── Constants ─────────────────────────────────────────────────────────────────
BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
SCORES_FILE = os.path.join(BASE_DIR, "scores.json")
SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")
APP_TITLE   = "Typing Speed Test  —  by Param Sangani"

SAMPLE_TEXTS = {
    "normal": [
        "The quick brown fox jumps over the lazy dog. This is a simple test of your typing speed. Try to type it as fast as you can without making any mistakes.",
        "Programming is the process of creating a set of instructions that tell a computer how to perform a task. It can be done using a variety of computer programming languages.",
        "A journey of a thousand miles begins with a single step. Success is not final, failure is not fatal: it is the courage to continue that counts in the end.",
        "The Internet is a vast network that connects computers all over the world. Through the Internet, people can share information and communicate from anywhere with an Internet connection.",
        "Design is not just what it looks like and feels like. Design is how it works. Innovation distinguishes between a leader and a follower.",
    ],
    "numbers": [
        "In 1989, the World Wide Web was invented by Tim Berners-Lee. There are now over 1.8 billion websites.",
        "A year has 365 days, 52 weeks, and 12 months. An hour has 60 minutes, which is 3600 seconds.",
        "The distance from Earth to the Moon is about 238,855 miles or 384,400 kilometers.",
        "I need 4 apples, 2 bananas, 12 oranges, and 300 grams of flour to make this recipe for 8 people.",
    ],
    "hard": [
        "Email me at john.doe@example.com! We'll meet at 9:45 AM (EST) on Friday, 12/04/2026.",
        "function add(a, b) { return a + b; } // This is a simple JavaScript function! Isn't it cool?",
        "\"Wait!\" she shouted. \"Did you really buy 4,500 shares of $AAPL? That's crazy!\"",
        "The recipe calls for: 1/2 cup sugar, 3/4 tsp salt, & 2 tbsp oil. Bake @ 350F for ~45 mins.",
    ],
}

SPEED_RATINGS = [
    (120, "Lightning Fast!"),
    (100, "Excellent!"),
    (80,  "Great!"),
    (60,  "Good"),
    (40,  "Average"),
    (0,   "Keep Practising"),
]


# ── Main Application ──────────────────────────────────────────────────────────
class TypingSpeedTestApp(ctk.CTk):
    """Main window for the Typing Speed Test desktop application."""

    def __init__(self):
        super().__init__()

        self.title(APP_TITLE)
        self.geometry("900x780")
        self.minsize(880, 720)

        # ── State ──────────────────────────────────────────────────────────────
        self.current_text     = ""
        self.start_time       = 0.0
        self.is_playing       = False
        self.timer_id         = None

        # Load preferences
        settings = self._load_settings()
        self.time_limit       = settings.get("time_limit", 60)
        self.difficulty       = settings.get("difficulty", "normal")
        
        self.current_mistakes = 0
        self.correct_chars    = 0
        self.final_wpm        = 0

        self.leaderboard = self._load_leaderboard()

        self._build_ui()
        
        # Set dropdowns to saved preferences
        self.time_var.set(f"{self.time_limit}s")
        self.diff_var.set(self.difficulty)
        
        self.reset_game()

        # Global hotkey: Escape → restart
        self.bind("<Escape>", lambda _: self.reset_game())

    # ── Persistence ───────────────────────────────────────────────────────────
    def _load_settings(self) -> dict:
        if not os.path.exists(SETTINGS_FILE):
            return {}
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def _save_settings(self) -> None:
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump({"time_limit": self.time_limit, "difficulty": self.difficulty}, f)
        except Exception:
            pass

    def _load_leaderboard(self) -> list:
        """Load leaderboard from disk; migrate old single-score format."""
        if not os.path.exists(SCORES_FILE):
            return []
        try:
            with open(SCORES_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                return data
            # Migrate legacy {"high_score": N} format
            old = data.get("high_score", 0)
            if old > 0:
                return [{"name": "Anonymous", "wpm": old, "acc": 100,
                         "date": datetime.now().isoformat(),
                         "timeLimit": 60, "difficulty": "normal"}]
        except (json.JSONDecodeError, IOError):
            pass
        return []

    def _save_leaderboard(self) -> None:
        try:
            with open(SCORES_FILE, "w", encoding="utf-8") as f:
                json.dump(self.leaderboard, f, indent=2)
        except IOError as e:
            print(f"[Warning] Could not save scores: {e}")

    # ── Leaderboard Helpers ───────────────────────────────────────────────────
    def _get_filtered_leaderboard(self) -> list:
        """Return top-5 entries matching current time limit + difficulty."""
        matches = [
            e for e in self.leaderboard
            if e.get("timeLimit", 60) == self.time_limit
            and e.get("difficulty", "normal") == self.difficulty
        ]
        matches.sort(key=lambda x: x["wpm"], reverse=True)
        return matches[:5]

    def _update_best_wpm_label(self) -> None:
        filtered = self._get_filtered_leaderboard()
        best = filtered[0]["wpm"] if filtered else 0
        self.best_wpm_label.configure(text=f"Best: {best}")

    def _refresh_leaderboard_panel(self) -> None:
        """Redraw the leaderboard textbox for the current category."""
        self.lb_box.configure(state="normal")
        self.lb_box.delete("1.0", "end")
        filtered = self._get_filtered_leaderboard()
        if not filtered:
            self.lb_box.insert("end", "\n  No scores yet — be the first!\n")
        else:
            header = f"  {'#':<4}{'Name':<15}{'WPM':>5}  {'Acc':>4}  {'Date':<12}\n"
            self.lb_box.insert("end", header)
            self.lb_box.insert("end", "  " + "─" * 46 + "\n")
            for rank, e in enumerate(filtered, 1):
                date_str = datetime.fromisoformat(e["date"]).strftime("%d %b %Y")
                line = (f"  {rank:<4}{e['name']:<15}{e['wpm']:>5} WPM"
                        f"  {e['acc']:>3}%  {date_str}\n")
                self.lb_box.insert("end", line)
        self.lb_box.configure(state="disabled")

    # ── UI Construction ───────────────────────────────────────────────────────
    def _build_ui(self) -> None:

        # ── Settings bar ──────────────────────────────────────────────────────
        settings = ctk.CTkFrame(self, fg_color="transparent")
        settings.pack(pady=(14, 4))

        ctk.CTkLabel(settings, text="Time Limit:").pack(side="left", padx=(0, 4))
        self.time_var = ctk.StringVar(value="60s")
        ctk.CTkComboBox(
            settings, values=["15s", "30s", "60s", "120s"],
            variable=self.time_var, command=self._on_settings_change, width=95
        ).pack(side="left", padx=(0, 18))

        ctk.CTkLabel(settings, text="Difficulty:").pack(side="left", padx=(0, 4))
        self.diff_var = ctk.StringVar(value="normal")
        ctk.CTkComboBox(
            settings, values=["normal", "numbers", "hard"],
            variable=self.diff_var, command=self._on_settings_change, width=125
        ).pack(side="left", padx=(0, 18))

        ctk.CTkLabel(settings, text="[Esc] Restart",
                     text_color="gray", font=("Roboto", 12)).pack(side="left")

        # ── Stats bar ─────────────────────────────────────────────────────────
        stats = ctk.CTkFrame(self, fg_color="transparent")
        stats.pack(pady=(4, 2), padx=24, fill="x")

        self.time_label = ctk.CTkLabel(stats, text="Time: --",     font=("Roboto", 18, "bold"))
        self.wpm_label  = ctk.CTkLabel(stats, text="WPM: 0",       font=("Roboto", 18, "bold"))
        self.acc_label  = ctk.CTkLabel(stats, text="Acc: 100%",    font=("Roboto", 18, "bold"))
        self.mis_label  = ctk.CTkLabel(stats, text="Mistakes: 0",  font=("Roboto", 18, "bold"),
                                       text_color="#e74c3c")
        self.best_wpm_label = ctk.CTkLabel(stats, text="Best: 0",  font=("Roboto", 18, "bold"),
                                           text_color="#f39c12")

        for lbl in (self.time_label, self.wpm_label, self.acc_label, self.mis_label):
            lbl.pack(side="left", padx=14)
        self.best_wpm_label.pack(side="right", padx=14)

        # ── Text display ──────────────────────────────────────────────────────
        self.text_display = ctk.CTkTextbox(
            self, font=("Roboto Mono", 18), height=130,
            state="disabled", wrap="word",
            fg_color="#1e1e2e", text_color="#cdd6f4")
        self.text_display.pack(pady=(12, 6), padx=36, fill="x")

        # ── Input field ───────────────────────────────────────────────────────
        self.input_field = ctk.CTkEntry(
            self, font=("Roboto Mono", 18),
            placeholder_text="Start typing here…", height=50)
        self.input_field.pack(pady=6, padx=36, fill="x")
        self.input_field.bind("<KeyRelease>", self._on_key_release)

        # ── Controls ──────────────────────────────────────────────────────────
        ctrl = ctk.CTkFrame(self, fg_color="transparent")
        ctrl.pack(pady=8)
        ctk.CTkButton(
            ctrl, text="  Start / Restart",
            font=("Roboto", 15, "bold"),
            command=self.reset_game, corner_radius=24
        ).pack(side="left", padx=8)

        # ── Result label ──────────────────────────────────────────────────────
        self.result_label = ctk.CTkLabel(
            self, text="", font=("Roboto", 17, "bold"), text_color="#2ecc71", wraplength=820)
        self.result_label.pack(pady=4, padx=36)

        # ── Leaderboard panel ─────────────────────────────────────────────────
        lb_card = ctk.CTkFrame(self)
        lb_card.pack(pady=6, padx=36, fill="x")

        ctk.CTkLabel(lb_card, text="Top 5  —  Current Category",
                     font=("Roboto", 13, "bold")).pack(pady=(8, 2))
        self.lb_box = ctk.CTkTextbox(
            lb_card, height=140, state="disabled",
            font=("Roboto Mono", 13), fg_color="transparent")
        self.lb_box.pack(fill="x", padx=8, pady=(0, 8))

        # ── Footer credit ─────────────────────────────────────────────────────
        ctk.CTkLabel(
            self,
            text="Developed by Param Sangani",
            font=("Roboto", 11),
            text_color="gray"
        ).pack(pady=(4, 10))

    # ── Event Handlers ────────────────────────────────────────────────────────
    def _on_settings_change(self, _: str) -> None:
        self.time_limit = int(self.time_var.get().replace("s", ""))
        self.difficulty = self.diff_var.get()
        self._save_settings()
        self._update_best_wpm_label()
        self._refresh_leaderboard_panel()
        self.reset_game()

    def _on_key_release(self, event) -> None:
        if event.keysym in ("Shift_L", "Shift_R", "Caps_Lock",
                             "Control_L", "Control_R", "Alt_L", "Alt_R", "Tab"):
            return
        self._check_typing()

    # ── Game Logic ────────────────────────────────────────────────────────────
    def reset_game(self) -> None:
        """Reset all state and pick a new prompt."""
        if self.timer_id:
            self.after_cancel(self.timer_id)
            self.timer_id = None

        self.time_limit       = int(self.time_var.get().replace("s", ""))
        self.difficulty       = self.diff_var.get()
        self.is_playing       = False
        self.current_mistakes = 0
        self.correct_chars    = 0

        self.current_text = random.choice(SAMPLE_TEXTS[self.difficulty])

        self.text_display.configure(state="normal")
        self.text_display.delete("1.0", "end")
        self.text_display.insert("1.0", self.current_text)
        self.text_display.configure(state="disabled")

        self.input_field.configure(state="normal", text_color="#cdd6f4")
        self.input_field.delete(0, "end")

        self.time_label.configure(text=f"Time: {self.time_limit}s")
        self.wpm_label.configure(text="WPM: 0")
        self.acc_label.configure(text="Acc: 100%")
        self.mis_label.configure(text="Mistakes: 0")
        self.result_label.configure(text="")

        self._update_best_wpm_label()
        self._refresh_leaderboard_panel()
        self.input_field.focus()

    def _check_typing(self) -> None:
        typed = self.input_field.get()

        if not self.is_playing and typed:
            self.is_playing = True
            self.start_time = time.time()
            self._tick()

        if not self.is_playing:
            return

        mistakes = sum(
            1 for i, ch in enumerate(typed)
            if i < len(self.current_text) and ch != self.current_text[i]
        )
        correct = sum(
            1 for i, ch in enumerate(typed)
            if i < len(self.current_text) and ch == self.current_text[i]
        )
        self.current_mistakes = mistakes
        self.correct_chars    = correct

        if typed:
            acc = max(0, round(((len(typed) - mistakes) / len(typed)) * 100))
            self.acc_label.configure(text=f"Acc: {acc}%")
            self.mis_label.configure(text=f"Mistakes: {mistakes}")

        if len(typed) >= len(self.current_text):
            self._end_game()

    def _tick(self) -> None:
        """Called every 100 ms while playing."""
        if not self.is_playing:
            return

        elapsed   = time.time() - self.start_time
        remaining = max(0.0, self.time_limit - elapsed)
        self.time_label.configure(text=f"Time: {remaining:.1f}s")

        if elapsed > 0 and self.correct_chars > 0:
            wpm = round((self.correct_chars / 5) / (elapsed / 60))
            self.wpm_label.configure(text=f"WPM: {wpm}")

        if elapsed >= self.time_limit:
            self._end_game(forced_time=self.time_limit)
            return

        self.timer_id = self.after(100, self._tick)

    def _end_game(self, forced_time: float | None = None) -> None:
        if not self.is_playing:
            return  # Guard against double-call

        self.is_playing = False
        if self.timer_id:
            self.after_cancel(self.timer_id)
            self.timer_id = None

        elapsed        = forced_time if forced_time else (time.time() - self.start_time)
        self.final_wpm = (max(0, round((self.correct_chars / 5) / (elapsed / 60)))
                          if elapsed > 0 else 0)

        total_typed = len(self.input_field.get())
        accuracy    = (round(((total_typed - self.current_mistakes) / total_typed) * 100)
                       if total_typed > 0 else 0)

        rating = next(label for threshold, label in SPEED_RATINGS if self.final_wpm >= threshold)

        self.time_label.configure(text=f"Time: {elapsed:.1f}s")
        self.wpm_label.configure(text=f"WPM: {self.final_wpm}")
        self.result_label.configure(
            text=f"{rating}   {self.final_wpm} WPM  |  Accuracy: {accuracy}%  |  Mistakes: {self.current_mistakes}")

        self.input_field.configure(state="disabled")

        filtered    = self._get_filtered_leaderboard()
        is_eligible = self.final_wpm > 0 and (
            len(filtered) < 5 or self.final_wpm > filtered[-1]["wpm"]
        )
        if is_eligible:
            self._prompt_high_score(accuracy)

    def _prompt_high_score(self, accuracy: int) -> None:
        dialog = ctk.CTkInputDialog(
            text=f"New High Score — {self.final_wpm} WPM!\n\nEnter your name:",
            title="High Score")
        raw  = dialog.get_input()
        name = (raw.strip() if raw else "") or "Anonymous"

        entry = {
            "name":       name,
            "wpm":        self.final_wpm,
            "acc":        accuracy,
            "date":       datetime.now().isoformat(),
            "timeLimit":  self.time_limit,
            "difficulty": self.difficulty,
        }
        self.leaderboard.append(entry)
        self._save_leaderboard()
        self._update_best_wpm_label()
        self._refresh_leaderboard_panel()


# ── Entry Point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = TypingSpeedTestApp()
    app.mainloop()
