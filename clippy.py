#!/usr/bin/env python3
"""
Clippy – Network as Code Assistant
A floating desktop assistant for network engineers, modeled after the original
Microsoft Clippy, but purpose-built for infrastructure-as-code workflows.

API: http://127.0.0.1:5151
  POST /message  {"text": "...", "duration": 6000}       — make Clippy say something
  POST /dismiss                                           — dismiss current message
  POST /idle                                              — cycle a built-in network tip
  POST /note     {"text": "..."}                         — save a quick note
  GET  /notes                                             — list all saved notes
  DELETE /notes                                           — clear all notes
  POST /remind   {"text": "...", "in_seconds": 60}       — set a timed reminder
  GET  /status                                            — current state / last message

Drag to reposition. Right-click for notes, reminders, and quit.
"""

import json
import math
import os
import platform
import sys
import threading
from datetime import datetime

import tkinter as tk
import yaml
from flask import Flask, request, jsonify


def _load_config() -> dict:
    defaults: dict = {
        "api": {"host": "127.0.0.1", "port": 5151},
        "display": {"always_on_top": True, "alpha": 0.97},
        "behavior": {"default_duration_ms": 7000},
    }
    cfg_path = os.environ.get("CLIPPY_CONFIG", "config.yaml")
    if os.path.exists(cfg_path):
        try:
            with open(cfg_path) as f:
                user = yaml.safe_load(f) or {}
            for k, v in user.items():
                if isinstance(v, dict):
                    defaults.setdefault(k, {}).update(v)
                else:
                    defaults[k] = v
        except Exception:
            pass
    port_env = os.environ.get("CLIPPY_PORT")
    if port_env:
        defaults["api"]["port"] = int(port_env)
    return defaults


_CONFIG = _load_config()
API_PORT = _CONFIG["api"]["port"]
NOTES_FILE = os.path.expanduser("~/.clippy_notes.json")
api = Flask(__name__)
_clippy: "Clippy | None" = None

# ── Cisco / Network-as-code personality ───────────────────────────────────────
IDLE_PHRASES = [
    "It looks like you're configuring a network!\nWould you like a template?",
    "Don't forget to validate your YAML\nbefore pushing to prod.",
    "Have you tried 'show ip route' recently?",
    "It looks like you're writing a BGP policy!\nNeed help with route-maps?",
    "Reminder: commit your network configs\nto version control!",
    "Detected a possible subnet overlap.\nWould you like help subnetting?",
    "It looks like you're building\nan Ansible playbook!",
    "Have you run a pre-deployment\nconfiguration diff?",
    "Pro tip: use 'ip helper-address' for\nDHCP across VLANs.",
    "Your OSPF adjacency might be\nmissing a 'network' statement.",
    "Don't forget to save your\nrunning-config to startup-config!",
    "It looks like you're writing\na Terraform module for networking!",
    "Reminder: document your VLANs\nin your source-of-truth system.",
    # Cisco-specific tips
    "Catalyst Center: use Templates\nfor consistent device onboarding.",
    "SD-WAN tip: check control connections\nwith 'show sdwan control connections'",
    "ISE tip: verify RADIUS server\nreachability before deploying policy.",
    "NX-OS tip: 'show platform resources'\nreveals ASIC and CPU health.",
    "Meraki tip: use Dashboard tags\nfor bulk configuration changes.",
    "ACI tip: verify BD-to-EPG bindings\nbefore deploying a new segment.",
    "CML tip: save your lab topology\nbefore shutting down the server.",
    "SD-WAN: check OMP peer state with\n'show sdwan omp peers'.",
    "Reminder: open a Cisco TAC case early\nif you see interface CRC errors.",
    "Catalyst Center: check inventory sync\nbefore pushing a template.",
    "It looks like you're editing a device\ntemplate. Test in a lab first!",
    "Have you rotated your API tokens\nfor DNAC and ISE lately?",
    "Tip: 'copy run start' after every\nchange — don't lose your work!",
]
_idle_idx = 0


# ── Notes helpers ──────────────────────────────────────────────────────────────

def _load_notes() -> list:
    if os.path.exists(NOTES_FILE):
        try:
            with open(NOTES_FILE) as f:
                return json.load(f)
        except Exception:
            return []
    return []


def _save_notes(notes: list) -> None:
    with open(NOTES_FILE, "w") as f:
        json.dump(notes, f, indent=2)


# ── Clippy widget ──────────────────────────────────────────────────────────────

class Clippy:
    W = 210
    H = 280
    TITLE = "Clippy – Network as Code"

    def __init__(self):
        self.root = tk.Tk()
        self.root.title(self.TITLE)
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.97)

        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = sw - self.W - 30
        y = sh - self.H - 80
        self.root.geometry(f"{self.W}x{self.H}+{x}+{y}")

        _is_linux = platform.system() == "Linux"
        if _is_linux:
            # Linux compositors don't support chroma-key via tkinter; use solid bg
            _bg = "#F0F0EE"
            self.root.configure(bg=_bg)
        else:
            _bg = "#01FE01"
            self.root.configure(bg=_bg)
            try:
                self.root.wm_attributes("-transparentcolor", _bg)
            except Exception:
                pass

        cfg_d = _CONFIG.get("display", {})
        self.root.attributes("-topmost", bool(cfg_d.get("always_on_top", True)))
        self.root.attributes("-alpha", float(cfg_d.get("alpha", 0.97)))

        self.canvas = tk.Canvas(
            self.root, width=self.W, height=self.H,
            bg=_bg,
            highlightthickness=1 if _is_linux else 0,
            highlightbackground="#CCCCCC" if _is_linux else _bg,
        )
        self.canvas.pack()

        self.frame = 0
        self.blink_open = True
        self.message: str | None = None
        self._msg_job = None
        self._dx = self._dy = 0

        self.canvas.bind("<Button-1>", self._drag_start)
        self.canvas.bind("<B1-Motion>", self._drag_move)

        self.menu = tk.Menu(self.root, tearoff=0)
        self.menu.add_command(label="Dismiss message", command=self.dismiss)
        self.menu.add_separator()
        self.menu.add_command(label="Add quick note…", command=self._quick_note)
        self.menu.add_command(label="Show recent notes", command=self._show_notes)
        self.menu.add_command(label="Set reminder…", command=self._quick_remind)
        self.menu.add_separator()
        self.menu.add_command(label="Quit Clippy", command=self.root.destroy)
        self.canvas.bind("<Button-2>", self._ctx)
        self.canvas.bind("<Button-3>", self._ctx)

        self._tick()

    # ── Public API (thread-safe) ───────────────────────────────────────────────

    def say(self, text: str, duration_ms: int = 7000) -> None:
        self.root.after(0, self._say, text, duration_ms)

    def dismiss(self) -> None:
        self.root.after(0, self._clear_msg)

    # ── Internal helpers ───────────────────────────────────────────────────────

    def _say(self, text: str, ms: int) -> None:
        self.message = text
        if self._msg_job:
            self.root.after_cancel(self._msg_job)
        self._msg_job = self.root.after(ms, self._clear_msg)

    def _clear_msg(self) -> None:
        self.message = None
        self._msg_job = None

    def _tick(self) -> None:
        self.frame += 1
        if self.frame % 100 == 0:
            self.blink_open = False
            self.root.after(130, self._unblink)
        self._draw()
        self.root.after(33, self._tick)

    def _unblink(self) -> None:
        self.blink_open = True

    # ── Quick note / reminder dialogs ─────────────────────────────────────────

    def _quick_note(self) -> None:
        dialog = tk.Toplevel(self.root)
        dialog.title("Clippy – Quick Note")
        dialog.attributes("-topmost", True)
        dialog.geometry("320x90")
        dialog.resizable(False, False)
        entry = tk.Entry(dialog, width=42, font=("Helvetica", 10))
        entry.pack(padx=10, pady=(12, 6))
        entry.focus_set()

        def _save():
            text = entry.get().strip()
            if text:
                notes = _load_notes()
                notes.append({"ts": datetime.now().isoformat(timespec="seconds"), "text": text})
                _save_notes(notes)
                self.say(f"Note saved!\n{text[:35]}", 4000)
            dialog.destroy()

        tk.Button(dialog, text="Save Note", command=_save).pack(pady=4)
        entry.bind("<Return>", lambda _e: _save())
        dialog.bind("<Escape>", lambda _e: dialog.destroy())

    def _quick_remind(self) -> None:
        dialog = tk.Toplevel(self.root)
        dialog.title("Clippy – Set Reminder")
        dialog.attributes("-topmost", True)
        dialog.geometry("320x120")
        dialog.resizable(False, False)

        tk.Label(dialog, text="Message:").pack(anchor="w", padx=10, pady=(8, 0))
        msg_entry = tk.Entry(dialog, width=42, font=("Helvetica", 10))
        msg_entry.pack(padx=10)
        msg_entry.focus_set()

        frame = tk.Frame(dialog)
        frame.pack(padx=10, pady=6, fill="x")
        tk.Label(frame, text="In (seconds):").pack(side="left")
        sec_entry = tk.Entry(frame, width=8)
        sec_entry.insert(0, "60")
        sec_entry.pack(side="left", padx=6)

        def _set():
            text = msg_entry.get().strip()
            try:
                seconds = max(1, int(sec_entry.get()))
            except ValueError:
                seconds = 60
            if text:
                def _fire():
                    self.say(f"Reminder:\n{text}", 12000)
                threading.Timer(seconds, _fire).start()
                self.say(f"Reminder set ({seconds}s)\n{text[:28]}", 3000)
            dialog.destroy()

        tk.Button(dialog, text="Set Reminder", command=_set).pack(pady=4)
        msg_entry.bind("<Return>", lambda _e: _set())
        dialog.bind("<Escape>", lambda _e: dialog.destroy())

    def _show_notes(self) -> None:
        notes = _load_notes()
        if not notes:
            self.say("No notes yet!\nRight-click → Add quick note", 5000)
            return
        recent = notes[-3:]
        lines = [f"• {n['text'][:28]}" for n in reversed(recent)]
        self.say("Recent notes:\n" + "\n".join(lines), 8000)

    # ── Drawing ────────────────────────────────────────────────────────────────

    def _draw(self) -> None:
        c = self.canvas
        c.delete("all")

        bubble_bottom = 0
        if self.message:
            bubble_bottom = self._draw_bubble(self.message)

        body_cy = bubble_bottom + 12 + 90
        self._draw_clippy(self.W // 2, body_cy)

        label_y = body_cy + 75
        if label_y < self.H - 6:
            c.create_text(
                self.W // 2, label_y,
                text="Network as Code Assistant",
                font=("Helvetica", 7), fill="#888", anchor="center",
            )

    def _draw_bubble(self, text: str) -> int:
        c = self.canvas
        W = self.W
        pad = 10
        max_ch = 26

        words = text.split()
        lines: list[str] = []
        cur: list[str] = []
        for word in words:
            if len(" ".join(cur + [word])) <= max_ch or not cur:
                cur.append(word)
            else:
                lines.append(" ".join(cur))
                cur = [word]
        if cur:
            lines.append(" ".join(cur))

        lh = 14
        inner_h = len(lines) * lh + pad * 2
        x1, y1, x2, y2 = 4, 4, W - 4, inner_h + 4
        r = 10

        c.create_rectangle(x1 + r, y1, x2 - r, y2, fill="#E8F4FD", outline="")
        c.create_rectangle(x1, y1 + r, x2, y2 - r, fill="#E8F4FD", outline="")
        for ox, oy, start, ext in [
            (x1, y1, 90, 90), (x2 - r * 2, y1, 0, 90),
            (x1, y2 - r * 2, 180, 90), (x2 - r * 2, y2 - r * 2, 270, 90),
        ]:
            c.create_arc(ox, oy, ox + r * 2, oy + r * 2,
                         start=start, extent=ext, fill="#E8F4FD", outline="")

        c.create_arc(x1, y1, x1 + r * 2, y1 + r * 2, start=90, extent=90,
                     style=tk.ARC, outline="#4A90D9", width=1)
        c.create_arc(x2 - r * 2, y1, x2, y1 + r * 2, start=0, extent=90,
                     style=tk.ARC, outline="#4A90D9", width=1)
        c.create_arc(x1, y2 - r * 2, x1 + r * 2, y2, start=180, extent=90,
                     style=tk.ARC, outline="#4A90D9", width=1)
        c.create_arc(x2 - r * 2, y2 - r * 2, x2, y2, start=270, extent=90,
                     style=tk.ARC, outline="#4A90D9", width=1)
        c.create_line(x1 + r, y1, x2 - r, y1, fill="#4A90D9")
        c.create_line(x1 + r, y2, x2 - r, y2, fill="#4A90D9")
        c.create_line(x1, y1 + r, x1, y2 - r, fill="#4A90D9")
        c.create_line(x2, y1 + r, x2, y2 - r, fill="#4A90D9")

        tx = W // 2
        c.create_polygon(tx - 8, y2, tx + 8, y2, tx + 2, y2 + 14,
                         fill="#E8F4FD", outline="")
        c.create_line(tx - 8, y2, tx + 2, y2 + 14, fill="#4A90D9")
        c.create_line(tx + 8, y2, tx + 2, y2 + 14, fill="#4A90D9")

        for i, line in enumerate(lines):
            c.create_text(
                W // 2, y1 + pad + i * lh + lh // 2,
                text=line, font=("Helvetica", 9), fill="#1a3a5c",
                anchor="center",
            )

        return y2 + 14

    def _draw_clippy(self, cx: int, cy: int) -> None:
        c = self.canvas
        f = self.frame

        fill = "#4A90D9"
        wire = "#1A5FA8"
        hi   = "#7AB8F0"

        c.create_oval(cx - 30, cy - 65, cx + 30, cy + 60,
                      fill=fill, outline=wire, width=3)
        c.create_oval(cx - 22, cy + 2, cx + 20, cy + 55,
                      fill="white", outline=wire, width=2)
        c.create_oval(cx - 13, cy + 12, cx + 11, cy + 45,
                      fill=fill, outline=wire, width=1)
        c.create_arc(cx - 25, cy - 60, cx + 5, cy - 20,
                     start=120, extent=80, style=tk.ARC, outline=hi, width=2)

        ey = cy - 32
        lx, rx = cx - 11, cx + 11
        ew, eh = 9, 12

        if self.blink_open:
            c.create_oval(lx - ew, ey - eh, lx + ew, ey + eh,
                          fill="white", outline="#333", width=1)
            c.create_oval(rx - ew, ey - eh, rx + ew, ey + eh,
                          fill="white", outline="#333", width=1)
            px = round(math.sin(f * 0.04) * 2)
            py = round(math.cos(f * 0.06) * 1)
            pr = 5
            c.create_oval(lx - pr + px, ey - pr + py, lx + pr + px, ey + pr + py,
                          fill="#111")
            c.create_oval(rx - pr + px, ey - pr + py, rx + pr + px, ey + pr + py,
                          fill="#111")
            c.create_oval(lx - 2 + px, ey - 5 + py, lx + 2 + px, ey - 1 + py,
                          fill="white")
            c.create_oval(rx - 2 + px, ey - 5 + py, rx + 2 + px, ey - 1 + py,
                          fill="white")
        else:
            c.create_line(lx - ew, ey, lx + ew, ey, fill="#444", width=2)
            c.create_line(rx - ew, ey, rx + ew, ey, fill="#444", width=2)

        by = ey - 15
        boff = -4 if self.message else 0
        c.create_line(lx - 9, by + 2 + boff, lx + 9, by - 2 + boff,
                      fill=wire, width=2, capstyle=tk.ROUND)
        c.create_line(rx - 9, by - 2 + boff, rx + 9, by + 2 + boff,
                      fill=wire, width=2, capstyle=tk.ROUND)

        my = ey + 18
        if self.message:
            c.create_arc(cx - 10, my - 4, cx + 10, my + 8,
                         start=200, extent=140, style=tk.ARC, outline="#333", width=2)
        else:
            c.create_arc(cx - 8, my - 2, cx + 8, my + 6,
                         start=210, extent=120, style=tk.ARC, outline="#444", width=2)

        swing = round(math.sin(f * 0.07) * 8)
        arm_y = cy - 18
        c.create_line(cx - 24, arm_y, cx - 44, arm_y + 10 + swing,
                      fill=wire, width=4, capstyle=tk.ROUND)
        c.create_oval(cx - 48, arm_y + 6 + swing, cx - 38, arm_y + 16 + swing,
                      fill=fill, outline=wire, width=2)
        c.create_line(cx + 24, arm_y, cx + 44, arm_y + 10 - swing,
                      fill=wire, width=4, capstyle=tk.ROUND)
        c.create_oval(cx + 38, arm_y + 6 - swing, cx + 48, arm_y + 16 - swing,
                      fill=fill, outline=wire, width=2)

    # ── Drag / context menu ────────────────────────────────────────────────────

    def _drag_start(self, e: tk.Event) -> None:
        self._dx, self._dy = e.x, e.y

    def _drag_move(self, e: tk.Event) -> None:
        x = self.root.winfo_x() + (e.x - self._dx)
        y = self.root.winfo_y() + (e.y - self._dy)
        self.root.geometry(f"+{x}+{y}")

    def _ctx(self, e: tk.Event) -> None:
        self.menu.tk_popup(e.x_root, e.y_root)

    def run(self) -> None:
        self.root.mainloop()


# ── Flask API routes ───────────────────────────────────────────────────────────

@api.route("/message", methods=["POST"])
def route_message():
    body = request.get_json(silent=True) or {}
    text = str(body.get("text", "")).strip()
    if not text:
        return jsonify(error='Missing "text" field'), 400
    duration = int(body.get("duration", 7000))
    if _clippy:
        _clippy.say(text, duration)
    return jsonify(status="ok", text=text, duration=duration)


@api.route("/dismiss", methods=["POST"])
def route_dismiss():
    if _clippy:
        _clippy.dismiss()
    return jsonify(status="ok")


@api.route("/idle", methods=["POST"])
def route_idle():
    global _idle_idx
    phrase = IDLE_PHRASES[_idle_idx % len(IDLE_PHRASES)]
    _idle_idx += 1
    if _clippy:
        _clippy.say(phrase)
    return jsonify(status="ok", text=phrase)


@api.route("/note", methods=["POST"])
def route_note():
    body = request.get_json(silent=True) or {}
    text = str(body.get("text", "")).strip()
    if not text:
        return jsonify(error='Missing "text" field'), 400
    notes = _load_notes()
    notes.append({"ts": datetime.now().isoformat(timespec="seconds"), "text": text})
    _save_notes(notes)
    if _clippy:
        _clippy.say(f"Note saved!\n{text[:35]}", 4000)
    return jsonify(status="ok", count=len(notes))


@api.route("/notes", methods=["GET"])
def route_notes_get():
    return jsonify(notes=_load_notes())


@api.route("/notes", methods=["DELETE"])
def route_notes_delete():
    _save_notes([])
    if _clippy:
        _clippy.say("Notes cleared!", 3000)
    return jsonify(status="ok")


@api.route("/remind", methods=["POST"])
def route_remind():
    body = request.get_json(silent=True) or {}
    text = str(body.get("text", "")).strip()
    seconds = max(1, int(body.get("in_seconds", 60)))
    if not text:
        return jsonify(error='Missing "text" field'), 400

    def _fire():
        if _clippy:
            _clippy.say(f"Reminder:\n{text}", 12000)

    threading.Timer(seconds, _fire).start()
    if _clippy:
        _clippy.say(f"Reminder set ({seconds}s)\n{text[:28]}", 3000)
    return jsonify(status="ok", in_seconds=seconds)


@api.route("/status", methods=["GET"])
def route_status():
    return jsonify(
        status="running",
        message=_clippy.message if _clippy else None,
    )


def _run_api() -> None:
    host = _CONFIG["api"]["host"]
    api.run(host=host, port=API_PORT, debug=False, use_reloader=False)


if __name__ == "__main__":
    # Windows console may not support UTF-8 emoji by default
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
        except Exception:
            pass

    threading.Thread(target=_run_api, daemon=True).start()

    print()
    print("Clippy - Network as Code Assistant")
    print(f"\nAPI  →  http://127.0.0.1:{API_PORT}")
    print()
    print('  POST /message  {"text": "...", "duration": 7000}')
    print("  POST /dismiss")
    print("  POST /idle                                         (cycle Cisco/NaC tips)")
    print('  POST /note     {"text": "..."}                    (save a quick note)')
    print("  GET  /notes                                        (list all saved notes)")
    print("  DELETE /notes                                      (clear all notes)")
    print('  POST /remind   {"text": "...", "in_seconds": 60}  (timed reminder)')
    print("  GET  /status")
    print()
    print("Right-click Clippy → Add quick note / Show recent notes / Set reminder / Quit")
    print()

    _clippy = Clippy()
    _clippy.run()
