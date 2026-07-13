# install.ps1 — Clippy Network as Code Assistant  (Windows)
# Usage: powershell -ExecutionPolicy Bypass -File install.ps1

Write-Host "============================================" -ForegroundColor Cyan
Write-Host " Clippy - Network as Code Assistant" -ForegroundColor Cyan
Write-Host " Installer for Windows" -ForegroundColor Cyan
Write-Host "============================================"
Write-Host ""

# ── Python check ──────────────────────────────────────────────────────────────
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    $python = Get-Command python3 -ErrorAction SilentlyContinue
}
if (-not $python) {
    Write-Host "ERROR: Python not found." -ForegroundColor Red
    Write-Host "Download from https://www.python.org/downloads/ (check 'Add to PATH')"
    exit 1
}

$pyVersion = & $python.Source --version 2>&1
Write-Host "Found $pyVersion"

# ── tkinter check ─────────────────────────────────────────────────────────────
$tkCheck = & $python.Source -c "import tkinter" 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "ERROR: tkinter not found." -ForegroundColor Red
    Write-Host "Re-install Python from python.org — tkinter is included by default."
    Write-Host "Make sure 'tcl/tk and IDLE' is checked during installation."
    exit 1
}

# ── pip install ───────────────────────────────────────────────────────────────
Write-Host ""
Write-Host "Installing Python dependencies..."
& $python.Source -m pip install --quiet -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: pip install failed." -ForegroundColor Red
    exit 1
}
Write-Host "Done."

# ── config setup ─────────────────────────────────────────────────────────────
if (-not (Test-Path "config.yaml")) {
    Copy-Item "config.example.yaml" "config.yaml"
    Write-Host "Created config.yaml from config.example.yaml (edit to customize)."
}

# ── launch ────────────────────────────────────────────────────────────────────
Write-Host ""
Write-Host "Launching Clippy..." -ForegroundColor Green
Write-Host "API will be available at http://127.0.0.1:5151"
Write-Host "Right-click the widget to quit."
Write-Host ""
& $python.Source clippy.py
