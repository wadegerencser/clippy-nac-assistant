# 📎 Clippy – Network as Code Assistant

> *"It looks like you're configuring a network! Would you like a template?"*

A faithful recreation of Microsoft's iconic Clippy — reimagined as a floating
desktop assistant for network engineers and infrastructure-as-code practitioners.
Clippy watches over your terminal, receives real-time alerts from your network
automation stack (Ansible, Terraform, NETCONF), and keeps you informed with
helpful tips — just like the original, but actually useful.

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Platform](https://img.shields.io/badge/platform-macOS%20%7C%20Linux%20%7C%20Windows-lightgrey)
![Docker](https://img.shields.io/badge/docker-ready-2496ED?logo=docker&logoColor=white)

---

## Features

- **Floating desktop widget** — always on top, transparent background, draggable
- **REST API** — any tool can POST a message and Clippy will display it
- **Network-aware personality** — 13 built-in network-as-code tips and hints
- **NETCONF integration** — monitor interface and BGP state changes live
- **Ansible callback** — Clippy announces the outcome of your playbook runs
- **Terraform local-exec** — get notified when infrastructure is provisioned
- **Docker / headless mode** — run the API server on Linux with no display
- **Webhook forwarding** — chain notifications to Slack, Teams, or custom endpoints
- **Cross-platform** — macOS, Linux (GUI or headless), Windows

---

## Quick Start

### macOS / Linux (desktop — one-liner)

```bash
git clone https://github.com/wadegerencser/clippy-nac-assistant && \
  cd clippy-nac-assistant && \
  pip3 install -r requirements.txt && \
  python3 clippy.py
```

### Windows (PowerShell — one-liner)

```powershell
git clone https://github.com/wadegerencser/clippy-nac-assistant; `
  cd clippy-nac-assistant; `
  pip install -r requirements.txt; `
  python clippy.py
```

### Docker (headless API server — one-liner)

```bash
docker run -d -p 5151:5151 --name clippy ghcr.io/wadegerencser/clippy-nac-assistant
```

### Docker Compose

```bash
git clone https://github.com/wadegerencser/clippy-nac-assistant && \
  cd clippy-nac-assistant && \
  docker compose up -d
```

---

## Prerequisites

| Requirement | Version |
|-------------|---------|
| Python      | 3.10+   |
| pip         | any     |
| tkinter     | bundled with Python (macOS: `brew install python-tk`) |
| Docker      | 24+ (optional) |
| Terraform   | 1.5+ (optional) |

```bash
# macOS — install Python with tkinter support
brew install python-tk

# Ubuntu / Debian
sudo apt-get install python3-tk python3-pip

# Windows — Python from python.org includes tkinter by default
```

---

## API Reference

Clippy listens on `http://127.0.0.1:5151` by default.

| Method | Endpoint    | Body / Params                                 | Description                        |
|--------|-------------|-----------------------------------------------|------------------------------------|
| POST   | `/message`  | `{"text": "...", "duration": 7000}`           | Make Clippy say something          |
| POST   | `/dismiss`  | —                                             | Dismiss the current message        |
| POST   | `/idle`     | —                                             | Trigger the next built-in NaC tip  |
| GET    | `/status`   | —                                             | Returns current message & status   |
| GET    | `/health`   | —                                             | Health check (headless mode)       |

### Examples

```bash
# Make Clippy say something
curl -s -X POST http://127.0.0.1:5151/message \
  -H 'Content-Type: application/json' \
  -d '{"text": "BGP peer 10.0.0.1 is DOWN!", "duration": 10000}'

# Trigger a built-in network tip
curl -s -X POST http://127.0.0.1:5151/idle

# Check current state
curl -s http://127.0.0.1:5151/status | python3 -m json.tool

# Dismiss
curl -s -X POST http://127.0.0.1:5151/dismiss
```

---

## Integrations

### NETCONF (ncclient)

Monitor interface and BGP state changes on any YANG-capable device:

```bash
pip install ncclient
python integrations/netconf_notify.py \
  --host 192.168.1.1 \
  --user admin \
  --password secret \
  --clippy http://127.0.0.1:5151 \
  --interval 30
```

Clippy will pop up a notification whenever an interface flaps or changes state.

### Ansible

Add the notify snippet to any playbook:

```yaml
- name: Clippy – task complete
  uri:
    url: "http://127.0.0.1:5151/message"
    method: POST
    body_format: json
    body:
      text: "Ansible: {{ inventory_hostname }} configured successfully!"
      duration: 8000
  ignore_errors: true
```

See `integrations/ansible_notify.yml` for a full example with a reusable role.

### Terraform

The included module uses `local-exec` to notify Clippy whenever AWS resources
are provisioned:

```bash
cd terraform
terraform init
terraform apply -var="key_name=my-keypair"
```

After `apply`, your desktop Clippy will display:
> *"Terraform: EC2 instance created! 1.2.3.4"*

### Webhook Forwarding (Slack, Teams, custom)

Edit `config.yaml`:

```yaml
webhooks:
  forward_to:
    - "https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK"
```

Every message sent to Clippy will also be forwarded to those URLs.

---

## Configuration

Edit `config.yaml` to customize behavior:

```yaml
api:
  host: "127.0.0.1"
  port: 5151

display:
  position: "bottom-right"
  always_on_top: true
  alpha: 0.97

behavior:
  default_duration_ms: 7000
  idle_tips: true

webhooks:
  forward_to: []

logging:
  level: "INFO"
  file: ""
```

Override any value with an environment variable: `CLIPPY_PORT=8080 python clippy.py`

---

## Project Structure

```
clippy-nac-assistant/
├── clippy.py               # Desktop GUI + API server (tkinter)
├── clippy_server.py        # Headless API server (Docker / Linux)
├── config.yaml             # Configuration
├── requirements.txt        # Python dependencies
├── Dockerfile              # Container build (headless mode)
├── docker-compose.yml      # Compose file
├── integrations/
│   ├── netconf_notify.py   # NETCONF → Clippy bridge (ncclient)
│   └── ansible_notify.yml  # Ansible task/role snippet
└── terraform/
    ├── main.tf             # AWS EC2 deployment + local-exec notify
    ├── variables.tf
    └── outputs.tf
```

---

## Running on Linux with a Display (X11)

```bash
# Local machine
python clippy.py

# SSH with X forwarding
ssh -X user@host
python clippy.py

# Docker with X11
docker run -d \
  -e DISPLAY=$DISPLAY \
  -v /tmp/.X11-unix:/tmp/.X11-unix \
  ghcr.io/wadegerencser/clippy-nac-assistant \
  python clippy.py
```

---

## Contributing

Pull requests welcome. Please open an issue first to discuss what you'd like to change.

1. Fork the repo
2. Create a feature branch (`git checkout -b feature/my-feature`)
3. Commit your changes
4. Push and open a PR

---

## License

MIT © Wade Gerencser

---

*Built with Python, tkinter, Flask, ncclient, and a healthy respect for the original.*
*Clippy is back — and this time he knows OSPF.*
