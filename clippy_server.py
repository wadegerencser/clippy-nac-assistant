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
  GET  /status
"""

import argparse
import logging
import os
import sys
import threading
import time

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
]

_idle_idx = 0
_current_message: str | None = None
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
    return cfg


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
    global _current_message
    body = request.get_json(silent=True) or {}
    text = str(body.get("text", "")).strip()
    if not text:
        return jsonify(error='Missing "text" field'), 400
    duration = int(body.get("duration", _config["behavior"]["default_duration_ms"]))
    _current_message = text
    log.info("CLIPPY SAYS: %s", text)
    threading.Thread(target=_forward, args=(text,), daemon=True).start()
    # Auto-clear after duration
    def _clear():
        global _current_message
        time.sleep(duration / 1000)
        _current_message = None
    threading.Thread(target=_clear, daemon=True).start()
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
