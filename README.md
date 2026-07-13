# 📎 Clippy – Network as Code Assistant

> *"It looks like you're configuring a network! Would you like a template?"*

A faithful recreation of Microsoft's iconic Clippy — reimagined as a floating
desktop assistant for network engineers and Cisco infrastructure practitioners.
Clippy watches over your terminal, pops up real-time alerts from your automation
stack (Ansible, Terraform, NETCONF, Webex), lets you jot quick notes, and keeps
you on track with helpful Cisco tips — just like the original, but actually useful.

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Platform](https://img.shields.io/badge/platform-macOS%20%7C%20Linux%20%7C%20Windows-lightgrey)
![Docker](https://img.shields.io/badge/docker-ready-2496ED?logo=docker&logoColor=white)

---

## Features

- **Floating desktop widget** — always on top, transparent background, draggable
- **REST API** — any tool can POST a message and Clippy will display it
- **Quick notes** — save timestamped notes from the CLI or right-click menu; persisted to `~/.clippy_notes.json`
- **Timed reminders** — set a reminder and Clippy pops it up after your chosen delay
- **Cisco-aware personality** — 25+ built-in Cisco/NaC tips (IOS-XE, SD-WAN, ISE, Catalyst Center, Meraki, ACI)
- **Cisco CLI Helper** — `cisco_helper.py` sends command references to Clippy for 25+ topics
- **Webex Teams integration** — forward Webex space messages to Clippy on your desktop
- **NETCONF integration** — monitor interface and BGP state changes live (IOS-XE, IOS-XR, NX-OS)
- **Ansible callback** — Clippy announces playbook outcomes
- **Terraform local-exec** — get notified when infrastructure is provisioned
- **Docker / headless mode** — run the API server on Linux with no display
- **Webhook forwarding** — chain notifications to Slack, Teams, or custom endpoints
- **Cross-platform** — macOS, Linux (GUI or headless), Windows

---

## Cisco Employee Quick Start

Everything below assumes Clippy is running (`python3 clippy.py`).

### Save a quick note while troubleshooting

```bash
# From the CLI
curl -s -X POST http://127.0.0.1:5151/note \
  -H 'Content-Type: application/json' \
  -d '{"text": "SR-12345: GigE0/0/1 on ASR-CORE-01 showing CRC errors"}'

# Or right-click the Clippy widget → "Add quick note…"
```

### Read your notes back

```bash
curl -s http://127.0.0.1:5151/notes | python3 -m json.tool
```

### Set a reminder before a change window

```bash
# Remind me in 10 minutes to push the config
curl -s -X POST http://127.0.0.1:5151/remind \
  -H 'Content-Type: application/json' \
  -d '{"text": "Push running-config to startup-config!", "in_seconds": 600}'
```

### Get a Cisco CLI quick-reference tip

```bash
# Show BGP troubleshooting commands in Clippy
python3 integrations/cisco_helper.py bgp

# List all available topics
python3 integrations/cisco_helper.py --list
```

### Alert yourself about a network event

```bash
curl -s -X POST http://127.0.0.1:5151/message \
  -H 'Content-Type: application/json' \
  -d '{"text": "BGP peer 10.0.0.1 is DOWN on ASR-EDGE-01!", "duration": 15000}'
```

### Alert your whole team via Webex

```bash
# Forward Webex space messages to your desktop Clippy
export WEBEX_TOKEN=<your-bot-token>
export WEBEX_ROOM_ID=<your-room-id>
python3 integrations/webex_notify.py

# Or send a one-shot announcement to your own Clippy
python3 integrations/webex_notify.py --announce "Maintenance window starting now!"
```

---

## Installation

### macOS / Linux (one-liner)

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

### Windows (PowerShell — one-liner)

```powershell
git clone https://github.com/wadegerencser/clippy-nac-assistant
cd clippy-nac-assistant
powershell -ExecutionPolicy Bypass -File install.ps1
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

| Method | Endpoint    | Body / Params                                          | Description                           |
|--------|-------------|--------------------------------------------------------|---------------------------------------|
| POST   | `/message`  | `{"text": "...", "duration": 7000}`                    | Make Clippy say something             |
| POST   | `/dismiss`  | —                                                      | Dismiss the current message           |
| POST   | `/idle`     | —                                                      | Trigger the next built-in NaC tip     |
| POST   | `/note`     | `{"text": "..."}`                                      | Save a timestamped note               |
| GET    | `/notes`    | —                                                      | Return all saved notes as JSON        |
| DELETE | `/notes`    | —                                                      | Clear all saved notes                 |
| POST   | `/remind`   | `{"text": "...", "in_seconds": 60}`                    | Set a timed reminder                  |
| GET    | `/status`   | —                                                      | Returns current message & status      |
| GET    | `/health`   | —                                                      | Health check (headless mode)          |

### Examples

```bash
# Make Clippy say something
curl -s -X POST http://127.0.0.1:5151/message \
  -H 'Content-Type: application/json' \
  -d '{"text": "BGP peer 10.0.0.1 is DOWN!", "duration": 10000}'

# Save a quick note
curl -s -X POST http://127.0.0.1:5151/note \
  -H 'Content-Type: application/json' \
  -d '{"text": "Changed OSPF area 0 on CORE-01 at 14:32"}'

# List all notes
curl -s http://127.0.0.1:5151/notes | python3 -m json.tool

# Clear notes
curl -s -X DELETE http://127.0.0.1:5151/notes

# Set a reminder
curl -s -X POST http://127.0.0.1:5151/remind \
  -H 'Content-Type: application/json' \
  -d '{"text": "Check OSPF neighbors after failover", "in_seconds": 300}'

# Trigger a built-in tip
curl -s -X POST http://127.0.0.1:5151/idle

# Dismiss
curl -s -X POST http://127.0.0.1:5151/dismiss

# Check current state
curl -s http://127.0.0.1:5151/status | python3 -m json.tool
```

---

## Right-Click Menu

Right-clicking the Clippy widget opens a context menu with:

- **Dismiss message** — clear the current speech bubble
- **Add quick note…** — opens a small dialog to type and save a note instantly
- **Show recent notes** — Clippy pops up your last 3 notes in the speech bubble
- **Set reminder…** — opens a dialog to type a message and a delay in seconds
- **Quit Clippy** — exit the application

Notes are saved to `~/.clippy_notes.json` and persist across sessions.

---

## Integrations

### Cisco CLI Helper

`integrations/cisco_helper.py` sends quick-reference Cisco command hints to Clippy.
No device connection needed — it's a local reference lookup.

```bash
# Install dependency
pip3 install requests

# Look up a topic
python3 integrations/cisco_helper.py bgp
python3 integrations/cisco_helper.py ospf
python3 integrations/cisco_helper.py sdwan
python3 integrations/cisco_helper.py ise
python3 integrations/cisco_helper.py dnac
python3 integrations/cisco_helper.py vlan
python3 integrations/cisco_helper.py save       # remind yourself to copy run start

# List every topic
python3 integrations/cisco_helper.py --list
```

Available topics: `bgp`, `ospf`, `vlan`, `interface`, `routing`, `acl`, `sdwan`,
`ise`, `dnac`, `meraki`, `nxos`, `ssh`, `dhcp`, `nat`, `qos`, `snmp`, `ntp`,
`tacacs`, `save`, `troubleshoot`, `aci`, `cml`, `spanning-tree`, `crypto`

### Webex Teams

`integrations/webex_notify.py` polls a Webex Teams space and forwards new messages
to your Clippy widget. Great for monitoring a NOC or ops channel without keeping
Webex open.

**Setup:**
1. Create a Webex bot at <https://developer.webex.com/my-apps/new/bot>
2. Add the bot to your team space
3. Get the Room ID: `curl -H "Authorization: Bearer <TOKEN>" https://webexapis.com/v1/rooms`

```bash
pip3 install requests

# Listener mode — polls every 15 seconds
export WEBEX_TOKEN=<your-bot-token>
export WEBEX_ROOM_ID=<your-room-id>
python3 integrations/webex_notify.py

# Adjust poll interval
python3 integrations/webex_notify.py --interval 30

# One-shot announcement to your own Clippy
python3 integrations/webex_notify.py --announce "Change window: 15 minutes remaining!"
```

### NETCONF (ncclient)

Monitor interface and BGP state changes on any YANG-capable device:

```bash
pip3 install ncclient
python3 integrations/netconf_notify.py \
  --host 192.168.1.1 \
  --user admin \
  --password secret \
  --clippy http://127.0.0.1:5151 \
  --interval 30
```

Clippy will pop up a notification whenever an interface flaps or changes state.
Supports Cisco IOS-XE, IOS-XR, and NX-OS.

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

See `integrations/ansible_notify.yml` for a full example with playbook start/end
notifications and a reusable role.

### Terraform

The included module uses `local-exec` to notify Clippy whenever AWS resources
are provisioned:

```bash
cd terraform
terraform init
terraform apply -var="key_name=my-keypair"
```

After `apply`, Clippy will display:
> *"Terraform: EC2 instance created! 1.2.3.4"*

### Webhook Forwarding (Slack, Teams, custom)

Edit `config.yaml` to forward every Clippy message to additional endpoints:

```yaml
webhooks:
  forward_to:
    - "https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK"
```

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

Override any value with an environment variable: `CLIPPY_PORT=8080 python3 clippy.py`

---

## Project Structure

```
clippy-nac-assistant/
├── clippy.py               # Desktop GUI + API server (tkinter + Flask)
├── clippy_server.py        # Headless API server (Docker / Linux)
├── config.yaml             # Configuration
├── requirements.txt        # Python dependencies
├── Dockerfile              # Container build (headless mode)
├── docker-compose.yml      # Compose file
├── integrations/
│   ├── cisco_helper.py     # Cisco CLI quick-reference → Clippy (25+ topics)
│   ├── webex_notify.py     # Webex Teams → Clippy bridge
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
python3 clippy.py

# SSH with X forwarding
ssh -X user@host
python3 clippy.py

# Docker with X11
docker run -d \
  -e DISPLAY=$DISPLAY \
  -v /tmp/.X11-unix:/tmp/.X11-unix \
  ghcr.io/wadegerencser/clippy-nac-assistant \
  python3 clippy.py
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
*Clippy is back — and this time he knows SD-WAN.*
