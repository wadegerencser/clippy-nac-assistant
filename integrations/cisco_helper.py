#!/usr/bin/env python3
"""
Cisco Helper – Quick-reference tips for Clippy

Sends context-aware Cisco IOS / IOS-XE / NX-OS / SD-WAN command hints
directly to your Clippy desktop widget.

Usage:
    python3 cisco_helper.py <keyword>
    python3 cisco_helper.py --list
    python3 cisco_helper.py --clippy http://127.0.0.1:5151 <keyword>

Examples:
    python3 cisco_helper.py bgp
    python3 cisco_helper.py ospf
    python3 cisco_helper.py sdwan
    python3 cisco_helper.py save
    python3 cisco_helper.py --list
"""

import argparse
import sys

import requests

TIPS: dict[str, str] = {
    "bgp": (
        "BGP Troubleshoot:\n"
        "show bgp summary\n"
        "show bgp neighbors <ip>\n"
        "debug ip bgp <ip> events"
    ),
    "ospf": (
        "OSPF Troubleshoot:\n"
        "show ip ospf neighbor\n"
        "show ip ospf database\n"
        "debug ip ospf adj"
    ),
    "vlan": (
        "VLAN Checklist:\n"
        "show vlan brief\n"
        "show interfaces trunk\n"
        "show spanning-tree vlan <id>"
    ),
    "interface": (
        "Interface Checks:\n"
        "show interfaces status\n"
        "show int counters errors\n"
        "show logging | inc <intf>"
    ),
    "routing": (
        "Routing Checks:\n"
        "show ip route\n"
        "show ip route summary\n"
        "traceroute <dst> source <src>"
    ),
    "acl": (
        "ACL Tips:\n"
        "show ip access-lists\n"
        "show access-list counters\n"
        "debug ip packet detail"
    ),
    "sdwan": (
        "SD-WAN Checks:\n"
        "show sdwan control connections\n"
        "show sdwan omp peers\n"
        "show sdwan bfd sessions"
    ),
    "ise": (
        "Cisco ISE Tips:\n"
        "Check auth policy order\n"
        "Verify RADIUS reachability\n"
        "Review live logs in ISE UI"
    ),
    "dnac": (
        "Catalyst Center Tips:\n"
        "Use Templates for onboarding\n"
        "Check Discovery job status\n"
        "Verify device credential sync"
    ),
    "meraki": (
        "Meraki Tips:\n"
        "Use Dashboard tags for bulk ops\n"
        "Check event log for errors\n"
        "Verify VLAN config under Addressing"
    ),
    "nxos": (
        "NX-OS Tips:\n"
        "show platform resources\n"
        "show feature | grep enabled\n"
        "show vpc brief"
    ),
    "ssh": (
        "SSH Tips:\n"
        "ip ssh version 2\n"
        "ip ssh time-out 60\n"
        "crypto key gen rsa mod 2048"
    ),
    "dhcp": (
        "DHCP Tips:\n"
        "show ip dhcp binding\n"
        "show ip dhcp pool\n"
        "ip helper-address <server>"
    ),
    "nat": (
        "NAT Tips:\n"
        "show ip nat translations\n"
        "show ip nat statistics\n"
        "debug ip nat"
    ),
    "qos": (
        "QoS Tips:\n"
        "show policy-map interface\n"
        "show mls qos\n"
        "show queue interface <intf>"
    ),
    "snmp": (
        "SNMP Tips:\n"
        "show snmp community\n"
        "show snmp host\n"
        "snmp-server trap-source <intf>"
    ),
    "ntp": (
        "NTP Tips:\n"
        "show ntp status\n"
        "show ntp associations\n"
        "ntp server <ip> prefer"
    ),
    "tacacs": (
        "TACACS+ Tips:\n"
        "test aaa group tacacs+ user pass\n"
        "debug tacacs\n"
        "show tacacs server-groups"
    ),
    "save": (
        "Save Config Reminder:\n"
        "copy running-config startup-config\n"
        "  -- or --\n"
        "write memory"
    ),
    "troubleshoot": (
        "General Troubleshoot:\n"
        "show logging | tail\n"
        "show processes cpu sorted\n"
        "show platform internal errors"
    ),
    "aci": (
        "ACI Tips:\n"
        "Verify BD-to-EPG bindings\n"
        "Check contract direction\n"
        "Use APIC Visore for object view"
    ),
    "cml": (
        "CML / DevNet Tips:\n"
        "Save topology before shutdown\n"
        "Use breakout node for ext access\n"
        "Enable VIRL2 license before labs"
    ),
    "spanning-tree": (
        "STP Tips:\n"
        "show spanning-tree summary\n"
        "show spanning-tree blockedports\n"
        "spanning-tree portfast default"
    ),
    "crypto": (
        "Crypto / PKI Tips:\n"
        "show crypto pki certificates\n"
        "show crypto ipsec sa\n"
        "show crypto isakmp sa"
    ),
}


def _clippy_say(base_url: str, text: str, duration_ms: int = 10000) -> None:
    try:
        r = requests.post(
            f"{base_url.rstrip('/')}/message",
            json={"text": text, "duration": duration_ms},
            timeout=5,
        )
        r.raise_for_status()
    except Exception as exc:
        print(f"[clippy] WARNING — could not reach Clippy: {exc}", file=sys.stderr)
        print(text)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Cisco Helper – send quick-reference tips to Clippy"
    )
    parser.add_argument("keyword", nargs="?", help="Topic to look up (e.g. bgp, ospf, vlan)")
    parser.add_argument("--list", action="store_true", help="List all available keywords")
    parser.add_argument("--clippy", default="http://127.0.0.1:5151", help="Clippy API base URL")
    args = parser.parse_args()

    if args.list:
        print("Available keywords:")
        for k in sorted(TIPS):
            first_line = TIPS[k].split("\n")[0]
            print(f"  {k:<18} {first_line}")
        return

    if not args.keyword:
        parser.print_help()
        sys.exit(1)

    key = args.keyword.lower().strip()
    tip = TIPS.get(key)

    if not tip:
        matches = [k for k in TIPS if k.startswith(key) or key in k]
        if len(matches) == 1:
            tip = TIPS[matches[0]]
            key = matches[0]
        elif len(matches) > 1:
            print(f"Ambiguous '{args.keyword}'. Matches: {', '.join(sorted(matches))}")
            sys.exit(1)
        else:
            print(f"No tip for '{args.keyword}'. Run --list to see all keywords.")
            sys.exit(1)

    print(f"[cisco-helper] Sending tip for '{key}' to Clippy…")
    _clippy_say(args.clippy, tip)


if __name__ == "__main__":
    main()
