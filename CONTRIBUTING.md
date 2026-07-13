# Contributing

Thank you for your interest in contributing to Clippy – Network as Code Assistant.

## How to contribute

1. **Fork** the repository and create a feature branch from `main`.
2. **Make your changes** — see code style notes below.
3. **Test manually** on at least one platform (macOS, Linux, or Windows).
4. **Open a pull request** against `main` with a clear description of what changed and why.

## Code style

- Python: follow PEP 8. Use 4-space indentation, type hints where they add clarity.
- YAML: 2-space indentation, explicit `true`/`false` (not `yes`/`no`).
- Terraform: `terraform fmt` before committing.
- Keep functions focused — no function should do more than one thing.
- Default to writing no comments; only add one when the *why* is non-obvious.

## Reporting bugs

Open a GitHub Issue with:
- Platform and Python version
- Steps to reproduce
- What you expected vs. what happened
- Any relevant log output

## Security issues

Please **do not** open a public issue for security vulnerabilities.
See [SECURITY.md](SECURITY.md) for the responsible disclosure process.

## Code of conduct

Be respectful. Constructive criticism is welcome; personal attacks are not.
