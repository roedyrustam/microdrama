"""Hardened Live Local Production Studio HTTP server for Microdrama v4.1.

Security hardening:
- Localhost-only Origin/Host validation on state-mutating POST endpoints
- Blocks static GET access to hidden dotfiles (e.g. .microdramarc.json, .git, .microdrama-state.json)
"""
from __future__ import annotations

import http.server
import json
import pathlib
import urllib.parse
from typing import Any, Callable

from .exporters import EXPORT_TARGETS, build_export_bundle
from .policy_guard import audit_project_flow_policy

_LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1", "[::1]"}


def _is_local_host(headers: Any) -> bool:
    """Validate the Host header (port stripped, IPv6 literals supported)."""
    host = (headers.get("Host") or "").strip().lower()
    if not host:
        return True
    name = host.split("]")[0] + "]" if host.startswith("[") else host.split(":")[0]
    return name in _LOCAL_HOSTS


def _is_local_origin(headers: Any) -> bool:
    """Validate that Origin/Referer (if sent) and Host point to localhost only."""
    if not _is_local_host(headers):
        return False
    origin = headers.get("Origin")
    if origin:
        parsed = urllib.parse.urlparse(origin)
        if (parsed.hostname or "").lower() not in _LOCAL_HOSTS:
            return False
    return True


def _has_dotfile_segment(url_path: str) -> bool:
    cleaned = urllib.parse.unquote(url_path)
    parts = [p for p in cleaned.split("/") if p]
    return any(p.startswith(".") for p in parts)


def make_studio_handler(
    folder: pathlib.Path,
    verifier_module: Any,
    status_fn: Callable[[pathlib.Path, bool], dict[str, Any]],
    sync_fn: Callable[[pathlib.Path], int],
    rebuild_fn: Callable[[pathlib.Path], int],
) -> type[http.server.SimpleHTTPRequestHandler]:
    """Create a hardened StudioHandler class bound to a project folder."""
    state_file = folder / ".microdrama-state.json"

    class StudioHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *h_args: Any, **h_kwargs: Any) -> None:
            super().__init__(*h_args, directory=str(folder), **h_kwargs)

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _send_json(self, payload: dict[str, Any], code: int = 200) -> None:
            raw = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _read_state(self) -> dict[str, str]:
            if not state_file.exists():
                return {}
            try:
                data = json.loads(state_file.read_text(encoding="utf-8"))
                return data if isinstance(data, dict) else {}
            except Exception:
                return {}

        def _rebinding_blocked(self) -> bool:
            """A loopback-bound server must only answer to loopback host names (DNS rebinding)."""
            bound = str(self.server.server_address[0])
            return bound in {"127.0.0.1", "::1"} and not _is_local_host(self.headers)

        def do_HEAD(self) -> None:  # noqa: N802
            if self._rebinding_blocked() or _has_dotfile_segment(urllib.parse.urlparse(self.path).path):
                return self.send_error(403)
            return super().do_HEAD()

        def do_GET(self) -> None:  # noqa: N802
            if self._rebinding_blocked():
                return self._send_json({"error": "Host tidak diizinkan"}, code=403)
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path in {"/", ""}:
                self.path = "/board.html"
                return super().do_GET()
            if parsed.path == "/api/status":
                return self._send_json(status_fn(folder, False))
            if parsed.path == "/api/check":
                return self._send_json(verifier_module.run_checks(folder, strict=False))
            if parsed.path == "/api/policy-check":
                qs = urllib.parse.parse_qs(parsed.query)
                target = (qs.get("target") or [None])[0]
                return self._send_json(audit_project_flow_policy(folder, target_model=target))
            if parsed.path == "/api/state":
                return self._send_json(self._read_state())
            if parsed.path == "/api/export":
                qs = urllib.parse.parse_qs(parsed.query)
                target = (qs.get("target") or ["generic"])[0].lower()
                if target not in EXPORT_TARGETS:
                    return self._send_json({"error": f"Target tidak dikenal: {target}"}, code=400)
                return self._send_json(build_export_bundle(folder, verifier_module, target=target))
            if _has_dotfile_segment(parsed.path):
                return self._send_json({"error": "Akses ke berkas tersembunyi ditolak"}, code=403)
            return super().do_GET()

        def do_POST(self) -> None:  # noqa: N802
            if not _is_local_origin(self.headers):
                return self._send_json({"error": "Origin tidak diizinkan (hanya localhost)"}, code=403)
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path == "/api/sync":
                rc = sync_fn(folder)
                return self._send_json({"ok": rc == 0})
            if parsed.path == "/api/rebuild":
                rc = rebuild_fn(folder)
                return self._send_json({"ok": rc == 0})
            if parsed.path == "/api/state":
                try:
                    length = max(0, int(self.headers.get("Content-Length") or "0"))
                except ValueError:
                    return self._send_json({"error": "Content-Length tidak valid"}, code=400)
                raw = self.rfile.read(min(length, 65536)).decode("utf-8", errors="replace")
                try:
                    body = json.loads(raw) if raw else {}
                except json.JSONDecodeError:
                    return self._send_json({"error": "JSON tidak valid"}, code=400)
                if not isinstance(body, dict):
                    return self._send_json({"error": "Body harus objek JSON"}, code=400)
                key = str(body.get("key") or "").strip()
                val = str(body.get("value") or "").strip()
                if not key or val not in {"todo", "gen", "rev", "done"}:
                    return self._send_json({"error": "Key/value state tidak valid"}, code=400)
                state = self._read_state()
                state[key] = val
                state_file.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                return self._send_json({"ok": True, "key": key, "value": val})
            return self._send_json({"error": "Endpoint tidak dikenal"}, code=404)

    return StudioHandler
