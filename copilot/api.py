"""HTTP wrappers for the Phase 1 staff API and the Phase 2 customer API."""

from __future__ import annotations

import hmac
import json
import os
import queue
import re
import secrets
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from langsmith import Client
from pydantic import BaseModel

from copilot.agent import _trace_config, build_agent
from copilot.config import get_embeddings, get_model, get_vector_client
from copilot.customer_agent import (
    build_customer_agent,
    chat_once,
    chat_steps,
    check_login,
    load_customers,
)
from copilot.logs import log_event, summarize_logs
from copilot.store import Store
from copilot.tickets import approve_refund_ticket, reject_refund_ticket

try:
    from copilot.tickets import detect_handover, safe_triage
except ImportError:  # Feature 6 supplies the real handover detector
    from copilot.triage import LEGAL_WORDS, SAFETY_WORDS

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

    def _has_phrase(text: str, phrases: tuple[str, ...]) -> bool:
        """Match a whole word or phrase, case-insensitively."""
        pattern = "|".join(re.escape(phrase) for phrase in phrases)
        return re.search(rf"\b(?:{pattern})\b", text, re.IGNORECASE) is not None

    def detect_handover(text: str) -> str | None:
        """Fallback handover detection until Feature 6 provides the contract."""
        if _has_phrase(text, SAFETY_WORDS):
            return "safety"
        if _has_phrase(text, LEGAL_WORDS):
            return "legal"
        if _has_phrase(text, _HUMAN_PHRASES):
            return "asked_for_human"
        return None

    def safe_triage(text: str, model: Any, reason: str) -> dict[str, Any]:
        """Fallback triage until Feature 6 provides the real helper."""
        return {
            "category": "other",
            "priority": {"safety": "urgent", "legal": "high"}.get(reason, "normal"),
            "language": "mixed",
            "order_id": None,
            "summary": " ".join(text.split())[:120],
            "needs_human": False,
        }


class ChatRequest(BaseModel):
    """One staff message in one chat thread (Phase 1)."""

    thread_id: str
    message: str


class ApproveRequest(BaseModel):
    """A staff decision on a refund waiting for approval (Phase 1)."""

    thread_id: str
    decision: str
    reason: str = ""


class LoginRequest(BaseModel):
    """Customer login with the last four phone digits (Phase 2)."""

    customer_id: str
    last4: str


class CustomerChatRequest(BaseModel):
    """One customer message in one chat (Phase 2)."""

    chat_id: str
    message: str


class StaffLoginRequest(BaseModel):
    """Staff password login (bonus 2)."""

    password: str


class StaffReplyRequest(BaseModel):
    """Staff reply to one ticket."""

    ticket_id: str
    text: str


class StaffStatusRequest(BaseModel):
    """Staff status change for one ticket."""

    ticket_id: str
    status: str


class StaffTicketRequest(BaseModel):
    """Staff approval or detail action on one ticket."""

    ticket_id: str


class StaffRejectRequest(BaseModel):
    """Staff rejection with a reason."""

    ticket_id: str
    reason: str


def _last_reply(value: dict[str, Any]) -> str:
    """Find the final non-empty assistant text in an agent result."""
    for message in reversed(value.get("messages", [])):
        if isinstance(message, AIMessage) and message.text:
            return message.text
    return ""


def _pending_details(value: dict[str, Any], store: Store) -> dict[str, Any]:
    """Describe the refund an interrupt is waiting to run (Phase 1)."""
    args = value.get("args", {})
    order_id = str(args.get("order_id", ""))
    sku = str(args.get("sku", ""))
    reason = str(args.get("reason", ""))
    amount = store.check_refund(order_id, sku, reason).get("amount", 0)
    return {
        "order_id": order_id,
        "sku": sku,
        "reason": reason,
        "amount": amount,
    }


def _setting(name: str, default: str) -> str:
    """Read one non-secret setting from the environment."""
    load_dotenv()
    return os.getenv(name, default).strip()


def _max_messages(override: int | None) -> int:
    """Return the per-customer message limit from settings or the test."""
    if override is not None:
        return int(override)
    try:
        return int(_setting("MAX_MESSAGES_PER_10_MIN", "20"))
    except ValueError:
        return 20


def create_app(
    model: Any = None,
    store: Store | None = None,
    desk: Any = None,
    search: Any = None,
    customers: dict[str, dict[str, Any]] | None = None,
    log_path: str = "logs/copilot.jsonl",
    frontend_origin: str | None = None,
    max_messages: int | None = None,
    staff_password: str | None = None,
) -> FastAPI:
    """Build an app around injected dependencies; defaults come from settings.

    Agents, sessions, counters and pending decisions live on this app instance,
    never at module level, so two app instances never share state.
    """
    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> Any:
        """Flush background tracing when the service stops."""
        yield
        try:
            Client().flush()
        except Exception:
            pass

    app = FastAPI(title="QuickBasket support API", lifespan=lifespan)
    if frontend_origin:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=[frontend_origin],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    active_store = (
        store
        if store is not None
        else Store(db_path=_setting("DB_PATH", "db/quickbasket.db"))
    )
    active_customers = customers if customers is not None else load_customers()
    agents: dict[str, Any] = {}
    pending: dict[str, Any] = {}
    customer_agents: dict[str, Any] = {}
    checkpointers: dict[str, InMemorySaver] = {}
    tokens: dict[str, str] = {}
    staff_tokens: dict[str, float] = {}
    active_staff_password = (
        staff_password if staff_password is not None else _setting("STAFF_PASSWORD", "")
    )
    failed_logins: dict[str, list[float]] = {}
    locked: dict[str, float] = {}
    message_times: dict[str, list[float]] = {}

    def _get_desk() -> Any:
        nonlocal desk
        if desk is None:
            from copilot.tickets import TicketDesk

            desk = TicketDesk(db_path=_setting("DB_PATH", "db/quickbasket.db"))
        return desk

    def _get_search() -> Any:
        nonlocal search
        if search is None:
            from copilot.knowledge import HelpSearch

            search = HelpSearch(
                get_vector_client(),
                get_embeddings(),
                collection=_setting("QDRANT_COLLECTION", "quickbasket_help"),
                min_score=float(_setting("MIN_SCORE", "0.6")),
            )
        return search

    def _model() -> Any:
        return model if model is not None else get_model()

    def _agent_for(thread_id: str) -> Any:
        if thread_id not in agents:
            agents[thread_id] = build_agent(
                _model(),
                active_store,
                checkpointer=InMemorySaver(),
                log_path=log_path,
            )
        return agents[thread_id]

    def _customer_agent_for(
        customer_id: str, chat_id: str, on_step: Any | None = None
    ) -> Any:
        key = f"{customer_id}:{chat_id}"
        if key not in checkpointers:
            checkpointers[key] = InMemorySaver()
        if on_step is not None:
            return build_customer_agent(
                _model(),
                active_store,
                _get_desk(),
                _get_search(),
                active_customers,
                checkpointer=checkpointers[key],
                log_path=log_path,
                on_step=on_step,
            )
        if key not in customer_agents:
            customer_agents[key] = build_customer_agent(
                _model(),
                active_store,
                _get_desk(),
                _get_search(),
                active_customers,
                checkpointer=checkpointers[key],
                log_path=log_path,
            )
        return customer_agents[key]

    def _customer_from_header(authorization: str | None) -> str:
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Not logged in")
        customer_id = tokens.get(authorization[7:].strip())
        if not customer_id:
            raise HTTPException(status_code=401, detail="Not logged in")
        return customer_id

    def _staff_from_header(authorization: str | None) -> str:
        """Validate a staff session token, separate from customer tokens."""
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Staff login required")
        token = authorization[7:].strip()
        expiry = staff_tokens.get(token, 0.0)
        if expiry <= time.monotonic():
            raise HTTPException(status_code=401, detail="Staff login required")
        return token

    @app.post("/chat")
    def chat(request: ChatRequest) -> dict[str, Any]:
        """Run one staff turn; return a reply or the refund awaiting approval."""
        agent = _agent_for(request.thread_id)
        result = agent.invoke(
            {"messages": [HumanMessage(request.message)]},
            config=_trace_config(request.thread_id),
            context={"thread_id": request.thread_id},
            version="v2",
        )
        interrupts = getattr(result, "interrupts", ())
        if interrupts:
            pending[request.thread_id] = interrupts
            return {"pending": _pending_details(interrupts[0].value, active_store)}
        return {"reply": _last_reply(result.value)}

    @app.post("/approve")
    def approve(request: ApproveRequest) -> dict[str, Any]:
        """Resume a paused staff chat with the staff decision and log it."""
        if request.decision not in ("approve", "reject"):
            raise HTTPException(status_code=400, detail="Decision must be approve or reject")
        interrupts = pending.pop(request.thread_id, None)
        if not interrupts or request.thread_id not in agents:
            raise HTTPException(status_code=400, detail="No pending refund for this thread")

        log_event(
            log_path,
            "approval",
            tool="issue_refund",
            decision=request.decision,
            reason=request.reason,
            thread_id=request.thread_id,
        )
        decision: dict[str, Any] = {"type": request.decision}
        if request.decision == "reject":
            decision["message"] = request.reason
        decisions = {item.id: decision for item in interrupts}
        result = agents[request.thread_id].invoke(
            Command(resume=decisions),
            config=_trace_config(request.thread_id),
            context={"thread_id": request.thread_id},
            version="v2",
        )
        return {"reply": _last_reply(result.value), "decision": request.decision}

    @app.get("/tickets")
    def tickets() -> list[dict[str, Any]]:
        """Return the tickets created so far (Phase 1 staff view)."""
        return active_store.list_tickets()

    @app.get("/refunds")
    def refunds() -> list[dict[str, Any]]:
        """Return the refunds paid so far (Phase 1 staff view)."""
        return active_store.list_refunds()

    @app.get("/logs/summary")
    def logs_summary() -> dict[str, int]:
        """Return the same event counts as the terminal summary."""
        return summarize_logs(log_path)

    @app.get("/api/health")
    def api_health() -> dict[str, str]:
        """Public health check for the customer frontend."""
        return {"status": "ok"}

    @app.post("/api/login")
    def api_login(request: LoginRequest) -> dict[str, Any]:
        """Log a customer in with their ID and the last four phone digits."""
        now = time.monotonic()
        customer_id = request.customer_id.strip()
        expiry = locked.get(customer_id, 0.0)
        if expiry > now:
            log_event(log_path, "rate_limited", customer_id=customer_id, level="WARNING")
            raise HTTPException(status_code=429, detail="Too many wrong tries. Try again in 10 minutes.")
        if not check_login(active_customers, customer_id, request.last4):
            attempts = [t for t in failed_logins.get(customer_id, []) if now - t < 600]
            attempts.append(now)
            failed_logins[customer_id] = attempts
            log_event(
                log_path,
                "login",
                level="WARNING",
                customer_id=customer_id,
                ok=False,
            )
            if len(attempts) >= 5:
                locked[customer_id] = now + 600
            raise HTTPException(status_code=401, detail="Wrong customer ID or digits.")

        failed_logins.pop(customer_id, None)
        locked.pop(customer_id, None)
        token = secrets.token_urlsafe(32)
        tokens[token] = customer_id
        log_event(log_path, "login", customer_id=customer_id, ok=True)
        return {
            "token": token,
            "customer_id": customer_id,
            "name": active_customers[customer_id]["name"],
        }

    @app.post("/api/logout")
    def api_logout(authorization: str | None = Header(default=None)) -> dict[str, bool]:
        """End the session so its token stops working."""
        customer_id = _customer_from_header(authorization)
        tokens.pop(authorization[7:].strip(), None)
        log_event(log_path, "logout", customer_id=customer_id)
        return {"ok": True}

    def _prepare_turn(
        request: CustomerChatRequest, authorization: str | None
    ) -> tuple[str, dict[str, str] | None]:
        """Validate the token, count G15 and create a handover ticket if needed."""
        customer_id = _customer_from_header(authorization)
        now = time.monotonic()
        limit = _max_messages(max_messages)
        times = [t for t in message_times.get(customer_id, []) if now - t < 600]
        if len(times) >= limit:
            log_event(log_path, "rate_limited", customer_id=customer_id, level="WARNING")
            raise HTTPException(
                status_code=429,
                detail="Too many messages. Please wait a little and try again.",
            )
        times.append(now)
        message_times[customer_id] = times

        ticket: dict[str, str] | None = None
        reason = detect_handover(request.message)
        if reason:
            triaged = safe_triage(request.message, _model(), reason)
            created = _get_desk().create(
                customer_id=customer_id,
                reason=reason,
                summary=request.message[:200],
                category=str(triaged.get("category", "other")),
                priority=str(triaged.get("priority") or ""),
                chat_summary=request.message,
            )
            if created.get("ok"):
                ticket = {
                    "ticket_id": str(created["ticket_id"]),
                    "status": str(created["status"]),
                }
                log_event(
                    log_path,
                    "escalated",
                    customer_id=customer_id,
                    reason=reason,
                    ticket_id=ticket["ticket_id"],
                )
        return customer_id, ticket

    def _chunk_text(text: str, size: int = 60) -> list[str]:
        """Split checked reply text into readable SSE chunks."""
        if not text:
            return [""]
        parts: list[str] = []
        start = 0
        while start < len(text):
            end = min(start + size, len(text))
            if end < len(text):
                space = text.rfind(" ", start, end)
                if space > start:
                    end = space + 1
            parts.append(text[start:end])
            start = end
        return parts

    def _sse(event: str, payload: dict[str, Any]) -> str:
        """Format one server-sent event."""
        return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"

    @app.post("/api/chat")
    def api_chat(
        request: CustomerChatRequest,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        """Run one customer turn and return the reply, sources and ticket."""
        customer_id, ticket = _prepare_turn(request, authorization)

        try:
            outcome = chat_once(
                _customer_agent_for(customer_id, request.chat_id),
                customer_id,
                request.chat_id,
                request.message,
            )
        except Exception as exc:
            log_event(log_path, "error", customer_id=customer_id, error=str(exc))
            outcome = {
                "reply": "Sorry, something went wrong. I can create a ticket for our staff.",
                "sources": [],
                "ticket": None,
            }

        ticket = outcome.get("ticket") or ticket
        reply = outcome["reply"]
        if ticket:
            reply = (
                f"{reply.rstrip()} Ticket {ticket['ticket_id']} is {ticket['status']}. "
                "Our team replies within 24 hours."
            )
        return {
            "chat_id": request.chat_id,
            "reply": reply,
            "sources": outcome["sources"],
            "ticket": ticket,
        }

    @app.post("/api/chat/stream")
    def api_chat_stream(
        request: CustomerChatRequest,
        authorization: str | None = Header(default=None),
    ) -> StreamingResponse:
        """Stream tool steps, then checked reply chunks, then the done event."""
        customer_id, created_ticket = _prepare_turn(request, authorization)

        def generate() -> Any:
            events: queue.Queue[tuple[str, Any]] = queue.Queue()

            def work() -> None:
                try:
                    agent = _customer_agent_for(
                        customer_id,
                        request.chat_id,
                        on_step=lambda name: events.put(("step", {"tool": name})),
                    )
                    outcome = chat_steps(
                        agent, customer_id, request.chat_id, request.message
                    )
                    events.put(("result", outcome))
                except Exception as exc:
                    log_event(log_path, "error", customer_id=customer_id, error=str(exc))
                    events.put(("result", None))

            worker = threading.Thread(target=work, daemon=True)
            worker.start()
            while True:
                kind, payload = events.get()
                if kind == "step":
                    yield _sse("step", payload)
                    continue
                outcome = payload or {
                    "reply": "Sorry, something went wrong. I can create a ticket for our staff.",
                    "sources": [],
                    "ticket": None,
                }
                ticket = outcome.get("ticket") or created_ticket
                reply = outcome["reply"]
                if ticket:
                    reply = (
                        f"{reply.rstrip()} Ticket {ticket['ticket_id']} is {ticket['status']}. "
                        "Our team replies within 24 hours."
                    )
                for piece in _chunk_text(reply):
                    yield _sse("chunk", {"text": piece})
                yield _sse(
                    "done",
                    {"reply": reply, "sources": outcome["sources"], "ticket": ticket},
                )
                break

        return StreamingResponse(
            generate(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache"},
        )

    @app.get("/api/tickets")
    def api_tickets(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        """List only the logged-in customer's tickets."""
        customer_id = _customer_from_header(authorization)
        return {"tickets": _get_desk().for_customer(customer_id)}

    @app.post("/api/staff/login")
    def staff_login(request: StaffLoginRequest) -> dict[str, str]:
        """Issue an unguessable staff token from the configured password."""
        if not active_staff_password:
            raise HTTPException(status_code=503, detail="Staff password is not configured.")
        if not hmac.compare_digest(request.password, active_staff_password):
            raise HTTPException(status_code=401, detail="Wrong staff password.")
        token = secrets.token_urlsafe(32)
        staff_tokens[token] = time.monotonic() + 8 * 3600
        return {"token": token}

    @app.post("/api/staff/logout")
    def staff_logout(authorization: str | None = Header(default=None)) -> dict[str, bool]:
        """End one staff session."""
        token = _staff_from_header(authorization)
        staff_tokens.pop(token, None)
        return {"ok": True}

    @app.get("/api/staff/tickets")
    def staff_tickets(
        overdue: int = 0,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        """Return open tickets in T11 order, or overdue-first when requested."""
        _staff_from_header(authorization)
        desk = _get_desk()
        tickets = desk.overdue_tickets() if overdue else desk.open_tickets()
        return {"tickets": tickets}

    @app.get("/api/staff/ticket/{ticket_id}")
    def staff_ticket(
        ticket_id: str, authorization: str | None = Header(default=None)
    ) -> dict[str, Any]:
        """Return every T2 field for one ticket."""
        _staff_from_header(authorization)
        ticket = _get_desk().get(ticket_id)
        if ticket is None:
            raise HTTPException(status_code=404, detail="Ticket not found")
        return ticket

    @app.post("/api/staff/reply")
    def staff_reply(
        request: StaffReplyRequest, authorization: str | None = Header(default=None)
    ) -> dict[str, Any]:
        """Save a staff reply and set status to waiting_on_customer."""
        _staff_from_header(authorization)
        return _get_desk().reply(request.ticket_id, request.text)

    @app.post("/api/staff/status")
    def staff_status(
        request: StaffStatusRequest, authorization: str | None = Header(default=None)
    ) -> dict[str, Any]:
        """Change status only when T3 allows it."""
        _staff_from_header(authorization)
        return _get_desk().set_status(request.ticket_id, request.status)

    @app.post("/api/staff/approve")
    def staff_approve(
        request: StaffTicketRequest, authorization: str | None = Header(default=None)
    ) -> dict[str, Any]:
        """Approve a refund ticket after rechecking every refund rule."""
        _staff_from_header(authorization)
        return approve_refund_ticket(_get_desk(), active_store, request.ticket_id)

    @app.post("/api/staff/reject")
    def staff_reject(
        request: StaffRejectRequest, authorization: str | None = Header(default=None)
    ) -> dict[str, Any]:
        """Reject a refund ticket with a reason."""
        _staff_from_header(authorization)
        return reject_refund_ticket(_get_desk(), request.ticket_id, request.reason)

    dist = Path(__file__).resolve().parents[1] / "web" / "dist"
    if dist.is_dir():
        from fastapi.staticfiles import StaticFiles

        app.mount("/", StaticFiles(directory=str(dist), html=True), name="web")

    return app


def main() -> None:
    """Run the Phase 1 API locally with the model from settings."""
    import uvicorn

    uvicorn.run(create_app(get_model(), Store()), host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()
