# Clippy – Network as Code Assistant

> *"It looks like you're configuring a network! Would you like a template?"*

A faithful recreation of Microsoft's iconic Clippy — reimagined as a floating
desktop assistant for network engineers and infrastructure-as-code practitioners.
Clippy sits on your desktop, receives real-time alerts from your automation stack
(Ansible, Terraform, NETCONF), and keeps you informed with Cisco/NaC tips — just
like the original, but actually useful.

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)
![Platform](https://img.shields.io/badge/platform-macOS%20%7C%20Linux%20%7C%20Windows-lightgrey)
![Docker](https://img.shields.io/badge/docker-ready-2496ED?logo=docker&logoColor=white)

---

## Features

- **Floating desktop widget** — always on top, draggable, transparent on macOS/Windows; solid on Linux
- **REST API on port 5151** — any tool can POST a message; Clippy displays it
- **Cisco / NaC personality** — 25+ built-in network-as-code tips and hints
- **Quick notes & reminders** — right-click to save notes and set timed reminders
- **NETCONF integration** — monitor interface state changes live on IOS-XE devices
- **Ansible callback** — Clippy announces the outcome of your playbook runs
- **Terraform local-exec** — get notified when AWS infrastructure is provisioned
- **Docker / headless mode** — API-only server for Linux and CI/CD pipelines
- **Webhook forwarding** — chain notifications to Slack, Teams, or custom endpoints
- **config.yaml** — control port, transparency, duration, and webhooks without touching code
- **Cross-platform** — macOS, Linux (GUI or headless), Windows

---

## Quick Start

### macOS / Linux — one-liner

```bash
git clone https://github.com/wadegerencser/clippy-nac-assistant && \
  cd clippy-nac-assistant && \
  bash install.sh
```

Or manually:

```bash
pip3 install -r requirements.txt
cp config.example.yaml config.yaml   # edit to customize
python3 clippy.py
```

### Windows — one-liner (PowerShell)

```powershell
git clone https://github.com/wadegerencser/clippy-nac-assistant
cd clippy-nac-assistant
powershell -ExecutionPolicy Bypass -File install.ps1
```

Or manually:

```powershell
pip install -r requirements.txt
copy config.example.yaml config.yaml
python clippy.py
```

### Docker — headless API server

```bash
# Build and run locally
docker compose up -d

# Or pull and run directly
docker run -d -p 5151:5151 --name clippy ghcr.io/wadegerencser/clippy-nac-assistant
```

---

## Prerequisites

| Requirement | macOS | Linux | Windows |
|-------------|-------|-------|---------|
| Python 3.10+ | `brew install python-tk` | see below | [python.org](https://www.python.org/downloads/) |
| tkinter | bundled with above | separate pkg (see below) | bundled with Python |
| Docker (optional) | Docker Desktop | Docker Engine | Docker Desktop |
| Terraform (optional) | `brew install terraform` | [install guide](https://developer.hashicorp.com/terraform/install) | Chocolatey / winget |

**Linux tkinter install:**

```bash
# Ubuntu / Debian
sudo apt-get install python3-tk python3-pip

# Fedora / RHEL / CentOS
sudo dnf install python3-tkinter

# Arch Linux
sudo pacman -S tk

# Alpine
apk add py3-tkinter
```

---

## API Reference

Default endpoint: `http://127.0.0.1:5151`

| Method | Endpoint | Body | Description |
|--------|----------|------|-------------|
| POST | `/message` | `{"text": "...", "duration": 7000}` | Make Clippy say something |
| POST | `/dismiss` | — | Dismiss current message |
| POST | `/idle` | — | Cycle a built-in NaC tip |
| POST | `/note` | `{"text": "..."}` | Save a quick note |
| GET | `/notes` | — | List all saved notes |
| DELETE | `/notes` | — | Clear all notes |
| POST | `/remind` | `{"text": "...", "in_seconds": 60}` | Set a timed reminder |
| GET | `/status` | — | Current message & state |
| GET | `/health` | — | Health check (headless mode) |

### Examples

**macOS / Linux / Windows PowerShell:**
```bash
# Make Clippy say something
curl -X POST http://127.0.0.1:5151/message \
  -H "Content-Type: application/json" \
  -d "{\"text\": \"BGP peer 10.0.0.1 is DOWN!\", \"duration\": 10000}"

# Trigger a built-in tip
curl -X POST http://127.0.0.1:5151/idle

# Set a reminder
curl -X POST http://127.0.0.1:5151/remind \
  -H "Content-Type: application/json" \
  -d "{\"text\": \"Check maintenance window status\", \"in_seconds\": 300}"

# Check status
curl http://127.0.0.1:5151/status
```

**Windows cmd.exe (curl.exe):**
```cmd
curl -X POST http://127.0.0.1:5151/message -H "Content-Type: application/json" -d "{\"text\":\"BGP DOWN!\",\"duration\":8000}"
```

**PowerShell (Invoke-RestMethod):**
```powershell
Invoke-RestMethod -Uri http://127.0.0.1:5151/message `
  -Method POST -ContentType "application/json" `
  -Body '{"text": "Terraform apply complete!", "duration": 8000}'
```

---

## Configuration

Copy `config.example.yaml` to `config.yaml` before customizing.
`config.yaml` is gitignored — your webhook tokens will never be committed.

```bash
cp config.example.yaml config.yaml
```

```yaml
api:
  host: "127.0.0.1"   # 0.0.0.0 to accept remote connections
  port: 5151           # override with CLIPPY_PORT env var

display:
  always_on_top: true
  alpha: 0.97          # window opacity

behavior:
  default_duration_ms: 7000

webhooks:
  forward_to:
    - "https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK"
```

**Environment variable overrides** (no config file needed):
```bash
CLIPPY_PORT=8080 python3 clippy.py
CLIPPY_HOST=0.0.0.0 python3 clippy_server.py
```

---

## Integrations

### NETCONF (Cisco IOS-XE)

Monitor interface state changes on any YANG-capable device:

```bash
pip3 install -r requirements-netconf.txt
python3 integrations/netconf_notify.py \
  --host 192.168.1.1 \
  --user admin \
  --clippy http://127.0.0.1:5151 \
  --interval 30
```

Clippy pops up whenever an interface flaps.

### Ansible

Drop the `uri` task into any playbook (no extra modules needed):

```yaml
- name: Notify Clippy
  uri:
    url: "http://127.0.0.1:5151/message"
    method: POST
    body_format: json
    body:
      text: "{{ inventory_hostname }} config deployed!"
      duration: 8000
  ignore_errors: true
```

For a reusable role:
```yaml
- include_role:
    name: clippy_notify
  vars:
    clippy_text: "Deployment to {{ inventory_hostname }} succeeded!"
```
Role definition: `integrations/roles/clippy_notify/tasks/main.yml`

### Terraform

After `terraform apply`, your local Clippy gets a pop-up notification:

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars   # fill in key_name
terraform init && terraform apply
```

The `local-exec` provisioner in `main.tf` POSTs to `http://127.0.0.1:5151/message`
when each resource is created. Works on macOS, Linux, and Windows 10+ (curl bundled).

### Webhook forwarding (Slack, Teams, custom)

Edit `config.yaml`:
```yaml
webhooks:
  forward_to:
    - "https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK"
```

Every message sent to Clippy is also forwarded to those URLs as `POST {"text": "..."}`.

---

## Headless / Server Mode (Docker)

Run just the API server — no display required. Useful for CI/CD, Linux servers,
or team-shared alerting endpoints.

```bash
docker compose up -d
```

Send messages from any host on your network:
```bash
curl -X POST http://<server-ip>:5151/message \
  -H "Content-Type: application/json" \
  -d '{"text": "Pipeline passed!", "duration": 8000}'
```

**Build locally (air-gapped / public sector):**
```bash
docker build -t clippy-nac-assistant .
docker run -d -p 5151:5151 \
  -e CLIPPY_HOST=0.0.0.0 \
  clippy-nac-assistant
```

---

## Running the GUI on Linux (X11)

```bash
# Local machine with a display
python3 clippy.py

# SSH with X forwarding
ssh -X user@host
python3 clippy.py

# Docker with X11 pass-through
docker run -d \
  -e DISPLAY=$DISPLAY \
  -v /tmp/.X11-unix:/tmp/.X11-unix \
  clippy-nac-assistant python clippy.py
```

> On Linux without a compositor, the background is solid light-grey rather than
> transparent. All functionality is identical.

---

## Public Sector

This project is open source under the MIT License and follows the
[Federal Source Code Policy](https://sourcecode.cio.gov/) principles for
government-funded software: open by default, reusable, and publicly available.

**Deployment notes for US government / public sector environments:**

- **Air-gapped networks:** Build the Docker image locally (`docker build`) instead
  of pulling from a registry. No external calls are made at runtime.
- **Authentication:** The API binds to `127.0.0.1` by default. For multi-user or
  shared deployments, place a reverse proxy with mTLS or token auth in front of port 5151.
- **Secrets:** Webhook tokens live only in `config.yaml` (gitignored). Never commit
  credentials; use environment variables or a secrets manager for production.
- **Audit log:** Set `logging.level: DEBUG` and `logging.file: /var/log/clippy.log`
  in `config.yaml` to retain a full audit trail of all messages displayed.

---

## Project Structure

```
clippy-nac-assistant/
├── clippy.py                          # Desktop GUI + API server (tkinter)
├── clippy_server.py                   # Headless API server (Docker / Linux)
├── config.example.yaml                # Configuration template (copy → config.yaml)
├── requirements.txt                   # Core Python dependencies
├── requirements-netconf.txt           # Optional NETCONF deps (ncclient)
├── install.sh                         # One-click installer (macOS / Linux)
├── install.ps1                        # One-click installer (Windows PowerShell)
├── Dockerfile                         # Container build (headless mode)
├── docker-compose.yml                 # Compose file
├── .dockerignore
├── LICENSE
├── CONTRIBUTING.md
├── SECURITY.md
├── NOTICE                             # Third-party attribution
├── docs/
│   └── index.html                     # GitHub Pages — live demo with original Clippy
├── integrations/
│   ├── ansible_notify.yml             # Ansible demo playbook
│   ├── netconf_notify.py              # NETCONF → Clippy bridge (IOS-XE)
│   └── roles/
│       └── clippy_notify/
│           └── tasks/main.yml         # Reusable Ansible role
└── terraform/
    ├── main.tf                        # AWS EC2 deploy + local-exec notify
    ├── variables.tf
    ├── outputs.tf
    └── terraform.tfvars.example
```

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Bug reports and PRs are welcome.
Security issues: see [SECURITY.md](SECURITY.md) — do not open public issues for vulnerabilities.

---

## License

MIT © 2025 Wade Gerencser — see [LICENSE](LICENSE).

Clippy character animations courtesy of the [clippyjs](https://github.com/pi0/clippyjs)
open-source project. "Clippy" is a trademark of Microsoft Corporation.
See [NOTICE](NOTICE) for full third-party attribution.

---

*Clippy is back — and this time he knows OSPF.*
