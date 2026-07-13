# Security Policy

## Scope

This policy covers the Clippy – Network as Code Assistant application and all files
in this repository.

## Supported versions

| Version | Supported |
|---------|-----------|
| main    | Yes       |

## Reporting a vulnerability

**Do not open a public GitHub issue for security vulnerabilities.**

Please report security issues by emailing the maintainer directly via the contact
information on their GitHub profile, or by opening a
[GitHub Security Advisory](https://github.com/wadegerencser/clippy-nac-assistant/security/advisories/new)
(private disclosure).

Include:
- A description of the vulnerability
- Steps to reproduce
- Potential impact
- Any suggested mitigations

You will receive acknowledgement within 5 business days and a resolution timeline
within 10 business days.

## Security considerations for operators

- **Local API only:** `clippy.py` binds to `127.0.0.1` by default. Do not expose
  port 5151 to untrusted networks without authentication.
- **Webhook URLs:** `config.yaml` may contain webhook tokens. Never commit `config.yaml`
  with real credentials — use `config.example.yaml` as a template.
- **NETCONF credentials:** Do not pass `--password` on the command line on shared hosts
  (visible in `ps`). Omit the flag to be prompted interactively.
- **Docker:** The container image runs as a non-root user (`clippy`, UID 1001).
  Do not override `USER` in production deployments.
- **Federal / public sector deployments:** For air-gapped environments, build the Docker
  image locally (`docker build -t clippy .`) rather than pulling from a registry.
