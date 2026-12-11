# Security Policy

## Supported Versions

| Version | Supported |
|---|---|
| `4.0.x` | Yes |
| `3.0.x` | Security fixes only |
| `< 3.0` | No |

## Security Design Guarantees

- **Zero External Dependencies**: Reduces supply-chain risk by relying strictly on Python 3.10+ stdlib.
- **No Media API Keys Stored**: Microdrama never invokes external image/video generation APIs.
- **Hardened Live Studio (`serve`)**:
  - Binds to `127.0.0.1` by default.
  - Enforces localhost-only `Host`/`Origin` validation on all state-mutating `POST` endpoints.
  - Blocks static `GET` access to hidden dotfiles (`.microdramarc.json`, `.microdrama-state.json`, `.git`).
- **Safe GitHub API Client (`repo_topics.py`)**: Uses Python `urllib.request` with strict owner/repo regex validation and zero shell interpolation.

## Reporting a Vulnerability

If you discover a security vulnerability (for example, path traversal in `serve`, command injection in `dissect_video.py`, or XSS in `board.html`), please **do not** open a public issue with exploit details. Instead, open a private security advisory on GitHub Security Advisories for this repository and include reproduction steps. We aim to acknowledge reports within 72 hours.
