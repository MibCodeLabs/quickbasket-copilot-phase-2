"""Offline tests for Phase 2 bonus 5: reply-time targets (S1–S4)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import pytest

import copilot.cli as cli
from copilot.tickets import TARGET_HOURS, TicketDesk, due_at, is_overdue


def _ticket(priority: str, created_at: str = "2026-12-22T10:00:00") -> dict[str, Any]:
    """Build one ticket dict with a fixed creation time."""
    return {
        "ticket_id": "T-0001",
        "customer_id": "C-101",
        "order_id": "QB-1001",
        "reason": "not_found",
        "category": "other",
        "priority": priority,
        "status": "open",
        "summary": "Help",
        "chat_summary": "",
        "created_at": created_at,
        "updated_at": created_at,
        "staff_reply": "",
        "internal_note": "",
        "sku": None,
        "amount": None,
        "refund_reason": None,
        "seq": 1,
    }


def test_S1_a_urgent_due_one_hour() -> None:
    """Urgent tickets are due one hour after creation."""
    assert TARGET_HOURS["urgent"] == 1
    assert due_at(_ticket("urgent")) == datetime(2026, 12, 22, 11, 0, 0)


def test_S1_b_high_normal_low_due_times() -> None:
    """High is 4 h, normal 24 h and low 48 h."""
    assert due_at(_ticket("high")) == datetime(2026, 12, 22, 14, 0, 0)
    assert due_at(_ticket("normal")) == datetime(2026, 12, 23, 10, 0, 0)
    assert due_at(_ticket("low")) == datetime(2026, 12, 24, 10, 0, 0)


def test_S2_a_urgent_not_overdue_then_overdue() -> None:
    """An urgent ticket becomes overdue one minute past its target."""
    ticket = _ticket("urgent")
    assert is_overdue(ticket, datetime(2026, 12, 22, 10, 30)) is False
    assert is_overdue(ticket, datetime(2026, 12, 22, 11, 1)) is True


def test_S2_b_resolved_and_closed_excluded() -> None:
    """Resolved and closed tickets are never shown as overdue."""
    desk = TicketDesk(":memory:")
    first = desk.create("C-101", "safety", "Urgent", priority="urgent", created_at="2026-12-20T10:00:00")
    second = desk.create("C-103", "legal", "Closed", priority="urgent", created_at="2026-12-20T10:00:00")
    desk.set_status(first["ticket_id"], "resolved")
    desk.set_status(second["ticket_id"], "resolved")
    desk.set_status(second["ticket_id"], "closed")

    assert desk.overdue_tickets(now=datetime(2026, 12, 22, 12, 0)) == []


def test_S3_a_more_overdue_first() -> None:
    """Among overdue tickets, the earliest due time comes first."""
    desk = TicketDesk(":memory:")
    desk.create("C-101", "not_found", "Normal", priority="normal", created_at="2026-12-21T09:40:00")
    desk.create("C-103", "safety", "Urgent", priority="urgent", created_at="2026-12-22T09:55:00")

    overdue = desk.overdue_tickets(now=datetime(2026, 12, 22, 11, 0))

    assert [ticket["summary"] for ticket in overdue] == ["Normal", "Urgent"]


def test_S3_b_overdue_before_non_overdue() -> None:
    """Every overdue ticket appears before any non-overdue active ticket."""
    desk = TicketDesk(":memory:")
    desk.create("C-105", "safety", "Fresh urgent", priority="urgent", created_at="2026-12-22T10:55:00")
    desk.create("C-101", "not_found", "Old normal", priority="normal", created_at="2026-12-21T09:00:00")

    ordered = [
        ticket["summary"]
        for ticket in desk.open_tickets()
        if ticket["summary"] in ("Fresh urgent", "Old normal")
    ]
    assert ordered == ["Fresh urgent", "Old normal"]

    overdue = desk.overdue_tickets(now=datetime(2026, 12, 22, 11, 0))
    assert [ticket["summary"] for ticket in overdue] == ["Old normal"]


def test_S4_a_open_tickets_order_unchanged() -> None:
    """T11 open_tickets() still sorts urgent first, then oldest first."""
    desk = TicketDesk(":memory:")
    desk.create("C-101", "not_found", "Normal", priority="normal", created_at="2026-12-20T10:00:00")
    desk.create("C-103", "safety", "Urgent", priority="urgent", created_at="2026-12-22T10:00:00")

    ordered = [ticket["priority"] for ticket in desk.open_tickets()]

    assert ordered == ["urgent", "normal"]


def test_S4_b_staff_overdue_command(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: Any) -> None:
    """staff overdue prints overdue tickets; staff tickets keeps T11 order."""
    db = tmp_path / "sla.db"
    desk = TicketDesk(db_path=str(db))
    desk.create("C-101", "not_found", "Old normal", priority="normal", created_at="2026-12-21T09:00:00")
    desk.create("C-105", "safety", "Fresh urgent", priority="urgent", created_at="2026-12-22T10:55:00")
    monkeypatch.setattr(cli, "_db_path", lambda: str(db))
    class _FixedClock:
        now = staticmethod(lambda: datetime(2026, 12, 22, 11, 0))
        fromisoformat = staticmethod(datetime.fromisoformat)

    monkeypatch.setattr("copilot.tickets.datetime", _FixedClock)

    cli.main(["staff", "overdue"])
    printed = capsys.readouterr().out
    assert "Old normal" in printed
    assert "Fresh urgent" not in printed

    cli.main(["staff", "tickets"])
    listed = capsys.readouterr().out
    assert listed.index("Fresh urgent") < listed.index("Old normal")
