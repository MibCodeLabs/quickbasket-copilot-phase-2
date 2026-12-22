"""Ticket desk, handover and refund decisions for customers (T1–T13, X2–X4).

Money is always decided in plain Python through ``Store``; this module records
tickets and staff decisions in SQLite. The Phase 1 staff copilot is unchanged.
"""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from copilot.logs import log_event
from copilot.safety import mask_pii
from copilot.store import Store, normalize_order_id
from copilot.triage import LEGAL_WORDS, SAFETY_WORDS, triage_message

LOG_PATH = "logs/copilot.jsonl"
CUSTOMERS_PATH = Path(__file__).resolve().parents[1] / "data" / "customers.json"

REASONS = {
    "not_found": "normal",
    "asked_for_human": "normal",
    "refund_review": "high",
    "safety": "urgent",
    "legal": "high",
    "chat_flagged": "high",
    "tool_error": "normal",
}
STATUSES = ("open", "in_progress", "waiting_on_customer", "resolved", "closed")
MOVES = {
    "open": ("in_progress", "waiting_on_customer", "resolved"),
    "in_progress": ("waiting_on_customer", "resolved"),
    "waiting_on_customer": ("in_progress", "resolved"),
    "resolved": ("closed", "in_progress"),
    "closed": (),
}
_RANK = {"low": 0, "normal": 1, "high": 2, "urgent": 3}
TARGET_HOURS = {"urgent": 1, "high": 4, "normal": 24, "low": 48}
_CATEGORIES = {
    "order_status", "refund", "delivery_problem", "product_question", "complaint", "other"
}
_HUMAN_PHRASES = (
    "human",
    "real person",
    "talk to someone",
    "talk to a person",
    "customer care",
    "manager",
    "agent se baat",
    "insaan se baat",
    "kisi se baat",
    "banday se baat",
)
_TICKET_COLUMNS = (
    "ticket_id", "customer_id", "order_id", "reason", "category", "priority",
    "status", "summary", "chat_summary", "created_at", "updated_at",
    "staff_reply", "internal_note", "sku", "amount", "refund_reason", "seq",
)


def _has_phrase(text: str, phrases: tuple[str, ...]) -> bool:
    """Match whole words or phrases after normalising extra spaces."""
    normalized = " ".join(text.split())
    pattern = "|".join(re.escape(phrase) for phrase in phrases)
    return re.search(rf"\b(?:{pattern})\b", normalized, re.IGNORECASE) is not None


def detect_handover(text: str) -> str | None:
    """Return the handover reason, checking safety, legal then human (T4, T5)."""
    if _has_phrase(text, SAFETY_WORDS):
        return "safety"
    if _has_phrase(text, LEGAL_WORDS):
        return "legal"
    if _has_phrase(text, _HUMAN_PHRASES):
        return "asked_for_human"
    return None


def _customer_order_ids(customer_id: str) -> set[str]:
    """Return this customer's normalized order IDs from the given data."""
    raw = json.loads(CUSTOMERS_PATH.read_text(encoding="utf-8"))
    customer = next((item for item in raw if item.get("customer_id") == customer_id), None)
    if customer is None:
        return set()
    return {
        normalized
        for order_id in customer.get("order_ids", [])
        if (normalized := normalize_order_id(str(order_id))) is not None
    }


def _now() -> str:
    """Return the current time in the log's ISO format."""
    return datetime.now().isoformat(timespec="seconds")


def due_at(ticket: dict[str, Any]) -> datetime | None:
    """Return the reply deadline from priority and creation time, or None."""
    try:
        created = datetime.fromisoformat(str(ticket["created_at"]))
    except (KeyError, TypeError, ValueError):
        return None
    hours = TARGET_HOURS.get(str(ticket.get("priority", "")), TARGET_HOURS["normal"])
    return created + timedelta(hours=hours)


def is_overdue(ticket: dict[str, Any], now: datetime | None = None) -> bool:
    """Return True for an active ticket whose reply deadline has passed."""
    if ticket.get("status") in ("resolved", "closed"):
        return False
    deadline = due_at(ticket)
    if deadline is None:
        return False
    return (now or datetime.now()) > deadline


def safe_triage(text: str, model: Any, reason: str) -> dict[str, Any]:
    """Triage one message, falling back to reason defaults on any failure (T6)."""
    try:
        result = triage_message(text, model)
        data = result.model_dump()
        if not isinstance(data.get("summary"), str) or not data["summary"].strip():
            data["summary"] = text.strip()[:120] or "Support request"
        return data
    except Exception:
        return {
            "category": "other",
            "priority": REASONS.get(reason, "normal"),
            "language": "mixed",
            "order_id": None,
            "summary": " ".join(text.split())[:120] or "Support request",
            "needs_human": False,
        }


class TicketDesk:
    """A ticket desk stored in SQLite (T1)."""

    def __init__(self, db_path: str = ":memory:") -> None:
        self.db_path = db_path
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(db_path, check_same_thread=False)
        self._connection.row_factory = sqlite3.Row
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                ticket_id TEXT PRIMARY KEY,
                customer_id TEXT NOT NULL,
                order_id TEXT,
                reason TEXT NOT NULL,
                category TEXT NOT NULL,
                priority TEXT NOT NULL,
                status TEXT NOT NULL,
                summary TEXT NOT NULL,
                chat_summary TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                staff_reply TEXT NOT NULL DEFAULT '',
                internal_note TEXT NOT NULL DEFAULT '',
                sku TEXT,
                amount INTEGER,
                refund_reason TEXT,
                seq INTEGER NOT NULL
            )
            """
        )
        self._connection.commit()

    def _row(self, row: sqlite3.Row | None) -> dict[str, Any] | None:
        """Convert a SQLite row to a full ticket dict."""
        if row is None:
            return None
        return {key: row[key] for key in _TICKET_COLUMNS}

    def create(
        self,
        customer_id: str,
        reason: str,
        summary: str,
        category: str = "other",
        priority: str | None = None,
        order_id: str | None = None,
        chat_summary: str = "",
        refund: dict[str, Any] | None = None,
        created_at: str | None = None,
    ) -> dict[str, Any]:
        """Create a ticket or add a note to the customer's open ticket (T2, T4, T7)."""
        if not isinstance(summary, str) or not 1 <= len(summary) <= 200:
            return {"ok": False, "error": "Summary must be 1 to 200 characters"}
        if reason not in REASONS:
            return {"ok": False, "error": "Reason is not allowed"}

        normalized = normalize_order_id(order_id) if order_id else None
        open_ticket = self._find_open(customer_id, normalized, reason)
        if open_ticket is not None:
            note = f"{open_ticket['internal_note']}\n{summary}".strip()
            self._connection.execute(
                "UPDATE tickets SET internal_note = ?, updated_at = ? WHERE ticket_id = ?",
                (note, _now(), open_ticket["ticket_id"]),
            )
            self._connection.commit()
            return {
                "ok": True,
                "ticket_id": open_ticket["ticket_id"],
                "status": open_ticket["status"],
                "existing": True,
            }

        safe_category = category if category in _CATEGORIES else "other"
        wanted = str(priority) if priority else ""
        effective = REASONS[reason]
        if wanted in _RANK and _RANK[wanted] > _RANK[effective]:
            effective = wanted
        seq = self._connection.execute(
            "SELECT COALESCE(MAX(seq), 0) + 1 FROM tickets"
        ).fetchone()[0]
        ticket_id = f"T-{seq:04d}"
        timestamp = created_at or _now()
        safe_chat = mask_pii(chat_summary)[:500]
        self._connection.execute(
            """INSERT INTO tickets (
                ticket_id, customer_id, order_id, reason, category, priority,
                status, summary, chat_summary, created_at, updated_at,
                staff_reply, internal_note, sku, amount, refund_reason, seq
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', '', ?, ?, ?, ?)""",
            (
                ticket_id,
                customer_id,
                normalized,
                reason,
                safe_category,
                effective,
                "open",
                summary,
                safe_chat,
                timestamp,
                timestamp,
                refund.get("sku") if refund else None,
                refund.get("amount") if refund else None,
                refund.get("refund_reason") if refund else None,
                seq,
            ),
        )
        self._connection.commit()
        log_event(
            LOG_PATH,
            "ticket_created",
            customer_id=customer_id,
            ticket_id=ticket_id,
            reason=reason,
            priority=effective,
        )
        return {"ok": True, "ticket_id": ticket_id, "status": "open", "existing": False}

    def _find_open(
        self, customer_id: str, order_id: str | None, reason: str
    ) -> dict[str, Any] | None:
        """Find the one open ticket for this order, or this reason without an order."""
        if order_id is not None:
            row = self._connection.execute(
                "SELECT * FROM tickets WHERE customer_id = ? AND order_id = ? "
                "AND status NOT IN ('resolved', 'closed') ORDER BY seq LIMIT 1",
                (customer_id, order_id),
            ).fetchone()
        else:
            row = self._connection.execute(
                "SELECT * FROM tickets WHERE customer_id = ? AND order_id IS NULL "
                "AND reason = ? AND status NOT IN ('resolved', 'closed') "
                "ORDER BY seq LIMIT 1",
                (customer_id, reason),
            ).fetchone()
        return self._row(row)

    def get(self, ticket_id: str) -> dict[str, Any] | None:
        """Return every T2 field for one ticket, or None."""
        row = self._connection.execute(
            "SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,)
        ).fetchone()
        return self._row(row)

    def for_customer(self, customer_id: str) -> list[dict[str, Any]]:
        """Return only the public ticket fields for one customer (T10)."""
        rows = self._connection.execute(
            "SELECT * FROM tickets WHERE customer_id = ? ORDER BY seq", (customer_id,)
        ).fetchall()
        keys = ("ticket_id", "status", "summary", "order_id", "staff_reply")
        return [{key: row[key] for key in keys} for row in rows]

    def open_tickets(self) -> list[dict[str, Any]]:
        """Return open tickets, urgent first, then oldest first (T11)."""
        rows = self._connection.execute(
            "SELECT * FROM tickets WHERE status NOT IN ('resolved', 'closed')"
        ).fetchall()
        ordered = sorted(rows, key=lambda row: (-_RANK.get(row["priority"], 1), row["seq"]))
        return [self._row(row) for row in ordered]

    def overdue_tickets(self, now: datetime | None = None) -> list[dict[str, Any]]:
        """Return active overdue tickets with due_at, earliest deadline first (S2, S3)."""
        rows = self._connection.execute("SELECT * FROM tickets").fetchall()
        overdue: list[tuple[datetime, int, dict[str, Any]]] = []
        for row in rows:
            ticket = self._row(row)
            assert ticket is not None
            deadline = due_at(ticket)
            if deadline is not None and is_overdue(ticket, now):
                ticket["due_at"] = deadline.isoformat(timespec="seconds")
                overdue.append((deadline, int(ticket["seq"]), ticket))
        overdue.sort(key=lambda item: (item[0], item[1]))
        return [item[2] for item in overdue]

    def set_status(self, ticket_id: str, status: str) -> dict[str, Any]:
        """Change status only when T3 allows it."""
        ticket = self.get(ticket_id)
        if ticket is None:
            return {"ok": False, "error": "Ticket not found"}
        if status not in STATUSES:
            return {"ok": False, "error": "Status is not allowed"}
        if status not in MOVES[ticket["status"]]:
            return {"ok": False, "error": "Status change is not allowed"}
        self._connection.execute(
            "UPDATE tickets SET status = ?, updated_at = ? WHERE ticket_id = ?",
            (status, _now(), ticket_id),
        )
        self._connection.commit()
        log_event(
            LOG_PATH,
            "ticket_updated",
            customer_id=ticket["customer_id"],
            ticket_id=ticket_id,
            status=status,
        )
        return {"ok": True}

    def reply(self, ticket_id: str, text: str) -> dict[str, Any]:
        """Save a staff reply and mark the ticket waiting on the customer."""
        ticket = self.get(ticket_id)
        if ticket is None:
            return {"ok": False, "error": "Ticket not found"}
        self._connection.execute(
            "UPDATE tickets SET staff_reply = ?, status = 'waiting_on_customer', "
            "updated_at = ? WHERE ticket_id = ?",
            (text, _now(), ticket_id),
        )
        self._connection.commit()
        log_event(
            LOG_PATH,
            "ticket_updated",
            customer_id=ticket["customer_id"],
            ticket_id=ticket_id,
            status="waiting_on_customer",
        )
        return {"ok": True}

    def add_note(self, ticket_id: str, text: str) -> dict[str, Any]:
        """Append to the internal note without changing the status."""
        ticket = self.get(ticket_id)
        if ticket is None:
            return {"ok": False, "error": "Ticket not found"}
        note = f"{ticket['internal_note']}\n{text}".strip()
        self._connection.execute(
            "UPDATE tickets SET internal_note = ?, updated_at = ? WHERE ticket_id = ?",
            (note, _now(), ticket_id),
        )
        self._connection.commit()
        return {"ok": True}


def request_refund(
    store: Store,
    desk: TicketDesk,
    customer_id: str,
    order_id: str,
    sku: str,
    reason: str,
) -> dict[str, Any]:
    """Pay an eligible small refund or create a refund ticket (T8, X2)."""
    normalized = normalize_order_id(order_id)
    if normalized is None or normalized not in _customer_order_ids(customer_id):
        return {"result": "refused", "message": "Order not found"}
    checked = store.check_refund(normalized, sku, reason)
    if not checked["eligible"]:
        return {"result": "refused", "message": checked["message"]}
    amount = int(checked["amount"])
    if amount <= 1000:
        paid = store.issue_refund(normalized, sku, reason)
        if not paid["ok"]:
            return {"result": "refused", "message": paid["error"]}
        log_event(
            LOG_PATH,
            "refund_paid",
            customer_id=customer_id,
            refund_id=paid["refund_id"],
            amount=paid["amount"],
        )
        return {
            "result": "paid",
            "refund_id": paid["refund_id"],
            "amount": paid["amount"],
        }
    created = desk.create(
        customer_id=customer_id,
        reason="refund_review",
        summary=f"Refund request for {sku} in {normalized}",
        order_id=normalized,
        refund={"sku": sku, "amount": amount, "refund_reason": reason},
    )
    if not created.get("ok"):
        return {"result": "refused", "message": created.get("error", "")}
    log_event(
        LOG_PATH,
        "refund_ticket",
        customer_id=customer_id,
        ticket_id=created["ticket_id"],
        amount=amount,
    )
    return {
        "result": "ticket",
        "ticket_id": created["ticket_id"],
        "status": created["status"],
        "amount": amount,
    }


def approve_refund_ticket(
    desk: TicketDesk, store: Store, ticket_id: str
) -> dict[str, Any]:
    """Recheck every rule, then pay and resolve a refund ticket (T11)."""
    ticket = desk.get(ticket_id)
    if ticket is None or ticket["reason"] != "refund_review":
        return {"ok": False, "error": "Not a refund ticket"}
    paid = store.issue_refund(
        ticket["order_id"] or "", str(ticket["sku"]), str(ticket["refund_reason"])
    )
    if not paid["ok"]:
        return {"ok": False, "error": paid["error"]}
    desk.set_status(ticket_id, "resolved")
    log_event(
        LOG_PATH,
        "refund_paid",
        customer_id=ticket["customer_id"],
        refund_id=paid["refund_id"],
        amount=paid["amount"],
    )
    return {"ok": True, "refund_id": paid["refund_id"], "amount": paid["amount"]}


def reject_refund_ticket(
    desk: TicketDesk, ticket_id: str, reason: str
) -> dict[str, Any]:
    """Write the staff rejection reason and resolve the ticket (T11)."""
    if not reason.strip():
        return {"ok": False, "error": "Reason is required"}
    ticket = desk.get(ticket_id)
    if ticket is None:
        return {"ok": False, "error": "Ticket not found"}
    desk.reply(ticket_id, f"Rejected: {reason.strip()}")
    desk.set_status(ticket_id, "resolved")
    return {"ok": True}
