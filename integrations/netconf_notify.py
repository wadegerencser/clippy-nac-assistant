#!/usr/bin/env python3
"""
NETCONF → Clippy notifier

Connects to a network device via NETCONF (ncclient), subscribes to
event notifications or polls operational state, and forwards interesting
events to the Clippy API.

Usage:
    python netconf_notify.py \
        --host 192.168.1.1 \
        --user admin \
        --password secret \
        --clippy http://127.0.0.1:5151

Supported platforms: Cisco IOS-XE, IOS-XR, NX-OS (YANG-capable)
"""

import argparse
import getpass
import sys
import time
import xml.etree.ElementTree as ET

import requests
from ncclient import manager
from ncclient.operations import RPCError

# ── YANG filters ──────────────────────────────────────────────────────────────

# Poll interface oper state (IOS-XE Cisco-IOS-XE-interfaces-oper)
INTF_FILTER = """
<interfaces xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-interfaces-oper">
  <interface/>
</interfaces>
"""

# Poll BGP summary (IOS-XE Cisco-IOS-XE-bgp-oper)
BGP_FILTER = """
<bgp-state-data xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-bgp-oper">
  <neighbors/>
</bgp-state-data>
"""


def _clippy_say(base_url: str, text: str, duration_ms: int = 8000) -> None:
    try:
        r = requests.post(
            f"{base_url.rstrip('/')}/message",
            json={"text": text, "duration": duration_ms},
            timeout=5,
        )
        r.raise_for_status()
        print(f"[clippy] {text}")
    except Exception as exc:
        print(f"[clippy] WARNING — could not reach Clippy API: {exc}", file=sys.stderr)


def _parse_intf_state(xml_str: str) -> list[dict]:
    root = ET.fromstring(xml_str)
    ns = {"oc": "http://cisco.com/ns/yang/Cisco-IOS-XE-interfaces-oper"}
    results = []
    for intf in root.iter("{http://cisco.com/ns/yang/Cisco-IOS-XE-interfaces-oper}interface"):
        name = intf.findtext("{http://cisco.com/ns/yang/Cisco-IOS-XE-interfaces-oper}name", "?")
        oper = intf.findtext(
            ".//{http://cisco.com/ns/yang/Cisco-IOS-XE-interfaces-oper}oper-status", "?"
        )
        results.append({"name": name, "oper": oper})
    return results


def poll_loop(
    host: str,
    port: int,
    username: str,
    password: str,
    clippy_url: str,
    interval: int,
) -> None:
    prev_states: dict[str, str] = {}

    print(f"Connecting to {host}:{port} as {username} …")
    with manager.connect(
        host=host,
        port=port,
        username=username,
        password=password,
        hostkey_verify=False,
        device_params={"name": "iosxe"},
        timeout=30,
    ) as nc:
        print(f"Connected. Polling every {interval}s. Press Ctrl-C to stop.")
        _clippy_say(
            clippy_url,
            f"Connected to {host} via NETCONF!\nMonitoring interface states.",
        )

        while True:
            try:
                reply = nc.get(filter=("subtree", INTF_FILTER))
                intfs = _parse_intf_state(str(reply))

                for intf in intfs:
                    name, oper = intf["name"], intf["oper"]
                    prev = prev_states.get(name)
                    if prev is not None and prev != oper:
                        if oper == "if-oper-state-ready":
                            msg = f"{name} is now UP on {host}!"
                        else:
                            msg = f"Alert: {name} went {oper.upper()} on {host}!"
                        _clippy_say(clippy_url, msg, duration_ms=10_000)
                    prev_states[name] = oper

            except RPCError as exc:
                _clippy_say(clippy_url, f"NETCONF RPC error on {host}:\n{exc.message}")

            time.sleep(interval)


def main() -> None:
    p = argparse.ArgumentParser(description="NETCONF → Clippy notifier")
    p.add_argument("--host", required=True, help="Device IP/hostname")
    p.add_argument("--port", type=int, default=830)
    p.add_argument("--user", required=True)
    p.add_argument("--password", default="", help="Leave blank to prompt")
    p.add_argument("--clippy", default="http://127.0.0.1:5151", help="Clippy API base URL")
    p.add_argument("--interval", type=int, default=30, help="Poll interval (seconds)")
    args = p.parse_args()

    password = args.password or getpass.getpass(f"Password for {args.user}@{args.host}: ")

    try:
        poll_loop(args.host, args.port, args.user, password, args.clippy, args.interval)
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
