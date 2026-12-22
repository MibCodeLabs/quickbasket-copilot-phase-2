"""Offline structural tests for the React web chat under web/ (no Node needed)."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
SRC = WEB / "src"


def _read(path: Path) -> str:
    """Read a web source file as text."""
    return path.read_text(encoding="utf-8")


def _source_files() -> list[Path]:
    """Return the web files that ship to or build for the browser."""
    return [
        WEB / "index.html",
        WEB / "vite.config.js",
        WEB / "package.json",
        SRC / "main.jsx",
        SRC / "App.jsx",
        SRC / "CustomerChat.jsx",
        SRC / "StaffDesk.jsx",
        SRC / "StaffWeb.jsx",
        SRC / "styles.css",
    ]


def test_frontend_files_exist() -> None:
    """The moved app shell and both React views exist under web/."""
    for path in _source_files():
        assert path.exists(), f"missing {path}"


def test_frontend_uses_only_backend_endpoints() -> None:
    """Every request goes to the local backend, never to data or a provider."""
    customer = _read(SRC / "CustomerChat.jsx")
    staff = _read(SRC / "StaffDesk.jsx")
    for endpoint in ("/api/login", "/api/chat", "/api/tickets", "/api/logout"):
        assert endpoint in customer
    for endpoint in ("/chat", "/approve", "/tickets", "/refunds", "/logs/summary"):
        assert endpoint in staff
    for text in (customer, staff):
        assert "fetch(" in text
        assert "data/" not in text
        assert "generativelanguage" not in text


def test_frontend_customer_view_tokens() -> None:
    """The customer view has login, typing, sources, ticket and all three buttons."""
    customer = _read(SRC / "CustomerChat.jsx")
    for token in (
        "typing",
        "sources",
        "ticket",
        "My tickets",
        "Talk to a person",
        "New chat",
        "Log out",
        "Authorization",
    ):
        assert token in customer


def test_frontend_staff_panel_kept() -> None:
    """The staff desk still shows pending refunds and both decisions."""
    staff = _read(SRC / "StaffDesk.jsx")
    for token in ("pending", "order_id", "sku", "reason", "amount", "Approve", "Reject"):
        assert token in staff


def test_frontend_has_no_secret_or_provider_call() -> None:
    """No key, env secret or model-provider call reaches the browser."""
    for path in _source_files():
        text = _read(path)
        for token in ("GOOGLE_API_KEY", "AIza", "import.meta.env", "genai", ".env", "STAFF_PASSWORD"):
            assert token not in text, f"{token} found in {path}"


def test_frontend_vite_proxies_api() -> None:
    """Vite forwards /api and the staff paths to the local backend."""
    config = _read(WEB / "vite.config.js")

    assert "'/api'" in config
    for path in ("'/chat'", "'/approve'", "'/tickets'", "'/refunds'", "'/logs'"):
        assert path in config
    assert "127.0.0.1:8000" in config


def test_frontend_stream_tokens() -> None:
    """The customer view reads SSE steps and progressive reply chunks."""
    customer = _read(SRC / "CustomerChat.jsx")
    for token in ("/api/chat/stream", "ReadableStream", "event: step", "chunk", "done"):
        assert token in customer


def test_frontend_staff_web_tokens() -> None:
    """The staff web view has login, list, overdue view, detail and decisions."""
    staff_web = _read(SRC / "StaffWeb.jsx")
    for token in (
        "/api/staff/login",
        "/api/staff/tickets",
        "/api/staff/reply",
        "/api/staff/status",
        "/api/staff/approve",
        "/api/staff/reject",
        "Overdue first",
        "staff_reply",
        "internal_note",
    ):
        assert token in staff_web
