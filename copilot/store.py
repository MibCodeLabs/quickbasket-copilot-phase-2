"""Plain-Python store tools for orders, products, refunds and tickets.

No model is created or called here. Every money rule is checked again in code.
"""

from __future__ import annotations

import copy
import json
import re
import sqlite3
from datetime import date
from pathlib import Path
from typing import Any

from copilot.config import store_today
from copilot.safety import mask_pii

_ORDER_ID_RE = re.compile(r"^#?qb[\s-]?(\d{4})$", re.IGNORECASE)
_REASONS = {"damaged", "wrong_item", "missing", "expired", "not_working", "changed_mind"}
_ALL_CATEGORIES = {"fresh", "grocery", "household", "electronics"}
_ALLOWED_REASONS: dict[str, set[str]] = {
    "damaged": _ALL_CATEGORIES,
    "wrong_item": _ALL_CATEGORIES,
    "missing": _ALL_CATEGORIES,
    "expired": {"fresh", "grocery"},
    "not_working": {"electronics"},
    "changed_mind": {"grocery", "household"},
}
_TICKET_CATEGORIES = {
    "order_status",
    "refund",
    "delivery_problem",
    "product_question",
    "complaint",
    "other",
}
_PRIORITIES = {"low", "normal", "high", "urgent"}


def normalize_order_id(text: str) -> str | None:
    """Turn a customer's spelling of an order ID into ``QB-nnnn``.

    Lower case, a leading ``#``, a space or a missing dash are accepted.
    Anything else is not an order ID and returns ``None``.
    """
    match = _ORDER_ID_RE.match(text.strip())
    return f"QB-{match.group(1)}" if match else None


def _normalize_reason(reason: str) -> str | None:
    """Normalise a reason and return ``None`` when it is not one of the six."""
    value = reason.strip().lower().replace(" ", "_").replace("-", "_")
    return value if value in _REASONS else None


def _display_phone(phone: str) -> str:
    """Show only the first four and last two digits of a phone number (R3)."""
    digits = re.sub(r"\D", "", phone)
    return f"{digits[:4]}-*****{digits[-2:]}"


class Store:
    """A store with its own orders, products, tickets and refunds (R18)."""

    def __init__(
        self,
        data_dir: str | Path = "data",
        today: str | None = None,
        db_path: str | None = None,
    ) -> None:
        root = Path(data_dir)
        orders = json.loads((root / "orders.json").read_text(encoding="utf-8"))
        products = json.loads((root / "products.json").read_text(encoding="utf-8"))

        self._products: dict[str, dict[str, Any]] = {
            product["sku"].upper(): copy.deepcopy(product) for product in products
        }
        self._orders: dict[str, dict[str, Any]] = {}
        for raw in orders:
            order = copy.deepcopy(raw)
            order_id = normalize_order_id(str(raw["order_id"])) or str(raw["order_id"])
            order["order_id"] = order_id
            order["phone"] = _display_phone(str(raw["phone"]))
            order["note"] = mask_pii(str(raw["note"]))
            order["items"] = [self._enrich_line(item) for item in raw["items"]]
            self._orders[order_id] = order

        self.today = date.fromisoformat(today or store_today())
        self._tickets: list[dict[str, Any]] = []
        self._refunds: list[dict[str, Any]] = []
        self._refunded_lines: set[tuple[str, str]] = set()
        self._db: sqlite3.Connection | None = None
        if db_path is not None:
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
            self._db = sqlite3.connect(db_path, check_same_thread=False)
            self._db.execute(
                """CREATE TABLE IF NOT EXISTS refunds (
                    refund_id TEXT PRIMARY KEY, order_id TEXT NOT NULL,
                    sku TEXT NOT NULL, reason TEXT NOT NULL, amount INTEGER NOT NULL
                )"""
            )
            self._db.execute(
                """CREATE TABLE IF NOT EXISTS refunded_lines (
                    order_id TEXT NOT NULL, sku TEXT NOT NULL,
                    PRIMARY KEY (order_id, sku)
                )"""
            )
            self._db.execute(
                """CREATE TABLE IF NOT EXISTS store_tickets (
                    ticket_id TEXT PRIMARY KEY, summary TEXT NOT NULL,
                    category TEXT NOT NULL, priority TEXT NOT NULL, order_id TEXT
                )"""
            )
            self._db.commit()
            self._refunds = [
                {
                    "refund_id": row[0],
                    "order_id": row[1],
                    "sku": row[2],
                    "reason": row[3],
                    "amount": row[4],
                }
                for row in self._db.execute("SELECT * FROM refunds ORDER BY refund_id")
            ]
            self._refunded_lines = {
                (row[0], row[1])
                for row in self._db.execute("SELECT order_id, sku FROM refunded_lines")
            }
            self._tickets = [
                {
                    "ticket_id": row[0],
                    "summary": row[1],
                    "category": row[2],
                    "priority": row[3],
                    "order_id": row[4],
                }
                for row in self._db.execute("SELECT * FROM store_tickets ORDER BY ticket_id")
            ]

    def _enrich_line(self, item: dict[str, Any]) -> dict[str, Any]:
        """Add the product's name and category and the line total to one item."""
        product = self._products.get(str(item["sku"]).upper(), {})
        qty = int(item["qty"])
        price = int(item["price"])
        return {
            "sku": item["sku"],
            "name": product.get("name", ""),
            "category": product.get("category", ""),
            "qty": qty,
            "price": price,
            "line_total": qty * price,
        }

    def _find_line(self, order: dict[str, Any], sku: str) -> dict[str, Any] | None:
        """Find an item line by SKU, ignoring case."""
        wanted = sku.strip().upper()
        for line in order["items"]:
            if line["sku"].upper() == wanted:
                return line
        return None

    def get_order(self, order_id: str) -> dict[str, Any] | None:
        """Return a found order with masked personal data, or ``None``."""
        normalized = normalize_order_id(order_id)
        if normalized is None or normalized not in self._orders:
            return None
        return copy.deepcopy(self._orders[normalized])

    def find_products(self, query: str) -> list[dict[str, Any]]:
        """Return up to five products whose name or SKU contains the query."""
        text = query.strip().lower()
        if not text:
            return []
        hits: list[dict[str, Any]] = []
        for product in self._products.values():
            if text in product["name"].lower() or text in product["sku"].lower():
                hits.append(copy.deepcopy(product))
                if len(hits) == 5:
                    break
        return hits

    def check_refund(self, order_id: str, sku: str, reason: str) -> dict[str, Any]:
        """Check every refund rule and return eligibility, amount and message."""
        normalized = normalize_order_id(order_id)
        order = self._orders.get(normalized) if normalized else None
        if order is None:
            return self._refusal("Order not found")
        if order["status"] != "delivered":
            return self._refusal("Only delivered orders can be refunded")

        line = self._find_line(order, sku)
        if line is None:
            return self._refusal("Item is not in this order")

        clean_reason = _normalize_reason(reason)
        if clean_reason is None:
            return self._refusal("Reason is not allowed")
        if line["category"] not in _ALLOWED_REASONS[clean_reason]:
            return self._refusal("Reason is not allowed for this category")

        limit = 1 if line["category"] == "fresh" else 7
        days = (self.today - date.fromisoformat(order["delivered_on"])).days
        if days < 0 or days > limit:
            return self._refusal("Too late to refund this item")

        if (normalized, line["sku"].upper()) in self._refunded_lines:
            return self._refusal("This item line was already refunded")

        return {"eligible": True, "amount": line["line_total"], "message": "Eligible"}

    @staticmethod
    def _refusal(message: str) -> dict[str, Any]:
        """Build the refusal shape, with zero amount."""
        return {"eligible": False, "amount": 0, "message": message}

    def issue_refund(self, order_id: str, sku: str, reason: str) -> dict[str, Any]:
        """Issue a refund after rechecking every rule in code (R14)."""
        result = self.check_refund(order_id, sku, reason)
        if not result["eligible"]:
            return {"ok": False, "error": result["message"]}

        normalized = normalize_order_id(order_id)
        line = self._find_line(self._orders[normalized], sku)
        refund_id = f"RF-{len(self._refunds) + 1:04d}"
        self._refunds.append(
            {
                "refund_id": refund_id,
                "order_id": normalized,
                "sku": line["sku"],
                "reason": _normalize_reason(reason),
                "amount": result["amount"],
            }
        )
        self._refunded_lines.add((normalized, line["sku"].upper()))
        if self._db is not None:
            self._db.execute(
                "INSERT INTO refunds VALUES (?, ?, ?, ?, ?)",
                (
                    refund_id,
                    normalized,
                    line["sku"],
                    _normalize_reason(reason),
                    result["amount"],
                ),
            )
            self._db.execute(
                "INSERT INTO refunded_lines VALUES (?, ?)",
                (normalized, line["sku"].upper()),
            )
            self._db.commit()
        return {"ok": True, "refund_id": refund_id, "amount": result["amount"]}

    def create_ticket(
        self,
        summary: str,
        category: str,
        priority: str,
        order_id: str | None = None,
    ) -> dict[str, Any]:
        """Create a ticket, or refuse it without using a number (R15–R17)."""
        if not isinstance(summary, str) or not 1 <= len(summary) <= 200:
            return {"ok": False, "error": "Summary must be 1 to 200 characters"}
        if category not in _TICKET_CATEGORIES:
            return {"ok": False, "error": "Category is not allowed"}
        if priority not in _PRIORITIES:
            return {"ok": False, "error": "Priority is not allowed"}

        normalized: str | None = None
        if order_id is not None:
            normalized = normalize_order_id(order_id)
            if normalized is None or normalized not in self._orders:
                return {"ok": False, "error": "Order not found"}

        ticket_id = f"T-{len(self._tickets) + 1:04d}"
        self._tickets.append(
            {
                "ticket_id": ticket_id,
                "summary": summary,
                "category": category,
                "priority": priority,
                "order_id": normalized,
            }
        )
        if self._db is not None:
            self._db.execute(
                "INSERT INTO store_tickets VALUES (?, ?, ?, ?, ?)",
                (ticket_id, summary, category, priority, normalized),
            )
            self._db.commit()
        return {"ok": True, "ticket_id": ticket_id}

    def list_tickets(self) -> list[dict[str, Any]]:
        """Return a copy of this store's tickets."""
        return copy.deepcopy(self._tickets)

    def list_refunds(self) -> list[dict[str, Any]]:
        """Return a copy of this store's refunds."""
        return copy.deepcopy(self._refunds)
