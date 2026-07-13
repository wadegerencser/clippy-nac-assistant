#!/usr/bin/env python3
"""
Clippy – Network as Code Assistant  (headless / server mode)

Runs the REST API without a GUI — suitable for Docker, Linux servers, or
any environment without a display.  Incoming messages are logged and
optionally forwarded to configured webhooks.

Usage:
    python clippy_server.py [--config config.yaml] [--port 5151]

API:
  POST /message  {"text": "...", "duration": 7000}
  POST /dismiss
  POST /idle
  POST /note     {"text": "..."}
  GET  /notes
  DELETE /notes
  POST /remind   {"text": "...", "in_seconds": 60}
  GET  /status
  GET  /health
"""

import argparse
import json
import logging
import os
import sys
import threading
import time
from datetime import datetime

import requests
import yaml
from flask import Flask, request, jsonify

# ── Config ────────────────────────────────────────────────────────────────────

DEFAULT_CONFIG = {
    "api": {"host": "0.0.0.0", "port": 5151},
    "behavior": {"default_duration_ms": 7000},
    "webhooks": {"forward_to": []},
    "logging": {"level": "INFO", "file": ""},
}

IDLE_PHRASES = [
    "It looks like you're configuring a network! Would you like a template?",
    "Don't forget to validate your YAML before pushing to prod.",
    "Have you tried 'show ip route' recently?",
    "It looks like you're writing a BGP policy! Need help with route-maps?",
    "Reminder: commit your network configs to version control!",
    "Detected a possible subnet overlap. Would you like help subnetting?",
    "It looks like you're building an Ansible playbook!",
    "Have you run a pre-deployment configuration diff?",
    "Pro tip: use ip helper-address for DHCP across VLANs.",
    "Your OSPF adjacency might be missing a 'network' statement.",
    "Don't forget to save your running-config to startup-config!",
    "It looks like you're writing a Terraform module for networking!",
    "Reminder: document your VLANs in your source-of-truth system.",
    "Catalyst Center: use Templates for consistent device onboarding.",
    "SD-WAN tip: check control connections with 'show sdwan control connections'",
    "ISE tip: verify RADIUS server reachability before deploying policy.",
    "NX-OS tip: 'show platform resources' reveals ASIC and CPU health.",
    "SD-WAN: check OMP peer state with 'show sdwan omp peers'.",
    "Reminder: open a Cisco TAC case early if you see interface CRC errors.",
    "Tip: 'copy run start' after every change — don't lose your work!",
]

NOTES_FILE = os.path.expanduser("~/.clippy_notes.json")

_idle_idx = 0
_current_message: str | None = None
_clear_event: threading.Event | None = None
_config: dict = {}

api = Flask(__name__)
log = logging.getLogger("clippy")


def load_config(path: str) -> dict:
    cfg = dict(DEFAULT_CONFIG)
    if path and os.path.exists(path):
        with open(path) as f:
            user = yaml.safe_load(f) or {}
        for section, values in user.items():
            if isinstance(values, dict):
                cfg.setdefault(section, {}).update(values)
            else:
                cfg[section] = values
    # Environment overrides
    port_env = os.getenv("CLIPPY_PORT")
    if port_env:
        cfg["api"]["port"] = int(port_env)
    host_env = os.getenv("CLIPPY_HOST")
    if host_env:
        cfg["api"]["host"] = host_env
    return cfg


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


def _forward(text: str) -> None:
    urls = _config.get("webhooks", {}).get("forward_to", [])
    for url in urls:
        try:
            requests.post(url, json={"text": text}, timeout=5)
            log.debug("Forwarded to %s", url)
        except Exception as exc:
            log.warning("Webhook %s failed: %s", url, exc)


# ── Flask routes ──────────────────────────────────────────────────────────────

@api.route("/message", methods=["POST"])
def route_message():
    global _current_message, _clear_event
    body = request.get_json(silent=True) or {}
    text = str(body.get("text", "")).strip()
    if not text:
        return jsonify(error='Missing "text" field'), 400
    duration = int(body.get("duration", _config["behavior"]["default_duration_ms"]))
    # Cancel any in-flight auto-clear from a previous message
    if _clear_event is not None:
        _clear_event.set()
    _current_message = text
    ev = threading.Event()
    _clear_event = ev
    log.info("CLIPPY SAYS: %s", text)
    threading.Thread(target=_forward, args=(text,), daemon=True).start()
    def _auto_clear(event: threading.Event, secs: float) -> None:
        global _current_message, _clear_event
        if not event.wait(timeout=secs):   # False = timed out (not cancelled)
            _current_message = None
            _clear_event = None
    threading.Thread(target=_auto_clear, args=(ev, duration / 1000), daemon=True).start()
    return jsonify(status="ok", text=text, duration=duration)


@api.route("/dismiss", methods=["POST"])
def route_dismiss():
    global _current_message
    _current_message = None
    return jsonify(status="ok")


@api.route("/idle", methods=["POST"])
def route_idle():
    global _idle_idx
    phrase = IDLE_PHRASES[_idle_idx % len(IDLE_PHRASES)]
    _idle_idx += 1
    log.info("CLIPPY IDLE: %s", phrase)
    _current_message = phrase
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
    log.info("NOTE SAVED: %s", text)
    return jsonify(status="ok", count=len(notes))


@api.route("/notes", methods=["GET"])
def route_notes_get():
    return jsonify(notes=_load_notes())


@api.route("/notes", methods=["DELETE"])
def route_notes_delete():
    _save_notes([])
    log.info("Notes cleared")
    return jsonify(status="ok")


@api.route("/remind", methods=["POST"])
def route_remind():
    body = request.get_json(silent=True) or {}
    text = str(body.get("text", "")).strip()
    seconds = max(1, int(body.get("in_seconds", 60)))
    if not text:
        return jsonify(error='Missing "text" field'), 400

    def _fire():
        global _current_message
        _current_message = f"Reminder: {text}"
        log.info("REMINDER FIRED: %s", text)

    threading.Timer(seconds, _fire).start()
    log.info("REMINDER SET (%ss): %s", seconds, text)
    return jsonify(status="ok", in_seconds=seconds)


@api.route("/status", methods=["GET"])
def route_status():
    return jsonify(status="running", message=_current_message)


@api.route("/health", methods=["GET"])
def route_health():
    return jsonify(ok=True)


# ── Entry point ───────────────────────────────────────────────────────────────

def main() -> None:
    global _config
    parser = argparse.ArgumentParser(description="Clippy – Network as Code (headless)")
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--port", type=int)
    args = parser.parse_args()

    _config = load_config(args.config)
    if args.port:
        _config["api"]["port"] = args.port

    level = getattr(logging, _config["logging"]["level"].upper(), logging.INFO)
    log_file = _config["logging"].get("file", "")
    logging.basicConfig(
        level=level,
        format="%(asctime)s  %(levelname)-8s  %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            *([] if not log_file else [logging.FileHandler(log_file)]),
        ],
    )

    host = _config["api"]["host"]
    port = _config["api"]["port"]
    log.info("Clippy – Network as Code Assistant (headless mode)")
    log.info("API listening on http://%s:%s", host, port)
    api.run(host=host, port=port, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
