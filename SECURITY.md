# Security Policy

## Supported Versions

Security fixes are applied to the latest commit on the `main` branch.

| Version | Supported |
| --- | --- |
| `main` / latest release | Yes |
| Older commits | No |

## Reporting a Vulnerability

If you discover a security vulnerability in **questbox** (including `question-tracker` or `UwU_KlOuD_Storage-AsAnIndependentTool`), please report it responsibly via [GitHub Security Advisories](https://github.com/Ethan-da-Tech-Wizard/questbox/security/advisories/new).

Please include:

- A description of the vulnerability and affected component (`qb`, `kloud`, `kloud-vpn`, `kloud-sync`, or `kloud-schedule`).
- Steps to reproduce or a minimal proof of concept.
- Potential impact and any suggested remediation.

## Security Model & Hardening Notes

- **Local-first by default:** `kloud serve` and `kloud start` bind to `127.0.0.1` by default. Only pass `--host 0.0.0.0` on a trusted LAN or behind a WireGuard tunnel (`kloud-vpn`) with `--tls` enabled.
- **Secrets stay out of Git:** Runtime state (`.kloud/`, WireGuard private keys, TLS keys, and SQLite databases) is git-ignored and stored with owner-only (`0600`) permissions.
- **XSS & Header Hardening:** The embedded `kloud` web UI renders file names strictly via DOM `textContent` and event listeners (never `innerHTML` or inline handlers) and sends `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, and `X-Frame-Options: DENY` headers.
- **SQLite Safety:** `qb` uses parameterized queries for all CLI commands; `qb sql` is an intentional power-user command for the local database owner.
