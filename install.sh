#!/usr/bin/env bash
# install.sh — Clippy Network as Code Assistant  (macOS / Linux)
# Usage: bash install.sh
set -euo pipefail

echo "============================================"
echo " Clippy - Network as Code Assistant"
echo " Installer for macOS / Linux"
echo "============================================"
echo ""

OS="$(uname -s)"

# ── Python check ──────────────────────────────────────────────────────────────
if ! command -v python3 &>/dev/null; then
  echo "ERROR: python3 not found."
  echo "  macOS:  brew install python-tk"
  echo "  Ubuntu: sudo apt-get install python3 python3-pip python3-tk"
  exit 1
fi

PY_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo "Found Python $PY_VERSION"

# ── tkinter check (desktop mode) ─────────────────────────────────────────────
if ! python3 -c "import tkinter" &>/dev/null; then
  echo ""
  echo "tkinter not found. Installing..."
  case "$OS" in
    Darwin)
      if command -v brew &>/dev/null; then
        brew install python-tk
      else
        echo "ERROR: Homebrew not found. Install from https://brew.sh then run: brew install python-tk"
        exit 1
      fi
      ;;
    Linux)
      if command -v apt-get &>/dev/null; then
        sudo apt-get install -y python3-tk
      elif command -v dnf &>/dev/null; then
        sudo dnf install -y python3-tkinter
      elif command -v pacman &>/dev/null; then
        sudo pacman -S --noconfirm tk
      else
        echo "ERROR: Could not detect package manager. Install tkinter manually then re-run."
        exit 1
      fi
      ;;
    *)
      echo "ERROR: Unknown OS '$OS'. Install tkinter manually."
      exit 1
      ;;
  esac
fi

# ── pip install ───────────────────────────────────────────────────────────────
echo ""
echo "Installing Python dependencies..."
pip3 install --quiet -r requirements.txt
echo "Done."

# ── config setup ─────────────────────────────────────────────────────────────
if [ ! -f config.yaml ]; then
  cp config.example.yaml config.yaml
  echo "Created config.yaml from config.example.yaml (edit to customize)."
fi

# ── launch ────────────────────────────────────────────────────────────────────
echo ""
echo "Launching Clippy..."
echo "API will be available at http://127.0.0.1:5151"
echo "Right-click the widget to quit."
echo ""
python3 clippy.py
