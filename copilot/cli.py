"""Terminal commands for the support copilot (R27, L8, G8)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any
from uuid import uuid4

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.types import Command
from langsmith import Client

from copilot.agent import _trace_config, build_agent
from copilot.config import get_embeddings, get_model, get_vector_client
from copilot.knowledge import build_index
from copilot.logs import log_event, summarize_logs
from copilot.store import Store
from copilot.triage import triage_message

DEFAULT_LOG = "logs/copilot.jsonl"


def _show_pending(
    value: dict[str, Any], store: Store, log_path: str, thread_id: str
) -> dict[str, Any]:
    """Show refund details, ask staff for a decision and log it (G8, L6)."""
    args = value.get("args", {})
    order_id = str(args.get("order_id", ""))
    sku = str(args.get("sku", ""))
    reason = str(args.get("reason", ""))
    amount = store.check_refund(order_id, sku, reason).get("amount", 0)
    print(f"Refund pending approval: {order_id}, {sku}, {reason}, Rs {amount}")
    while True:
        choice = input("Approve or reject? (approve/reject): ").strip().lower()
        if choice in ("approve", "reject"):
            break
        print("Please type approve or reject.")
    decision_reason = (
        "staff approved" if choice == "approve" else input("Reason for rejection: ").strip()
    )
    log_event(
        log_path,
        "approval",
        tool="issue_refund",
        decision=choice,
        reason=decision_reason,
        thread_id=thread_id,
    )
    if choice == "approve":
        return {"type": "approve"}
    return {"type": "reject", "message": decision_reason}


def _run_turn(
    agent: Any,
    payload: Any,
    config: dict[str, Any],
    context: dict[str, str],
    store: Store,
    log_path: str,
) -> str:
    """Stream one turn, pausing for staff approval when a refund is requested."""
    reply = ""
    while True:
        resume: dict[str, Any] | None = None
        for chunk in agent.stream(
            payload,
            config=config,
            context=context,
            stream_mode="updates",
            version="v2",
        ):
            if chunk.get("type") not in (None, "updates"):
                continue
            data = chunk.get("data", {})
            if not isinstance(data, dict):
                continue
            for node, state in data.items():
                messages: list[Any] = state.get("messages", []) if isinstance(state, dict) else []
                if node == "tools":
                    for message in messages:
                        name = getattr(message, "name", None)
                        if name:
                            print(f"...using {name}", flush=True)
                for message in messages:
                    if isinstance(message, AIMessage) and message.text:
                        reply = message.text

            if "__interrupt__" in data:
                resume = {}
                for interrupt in data["__interrupt__"]:
                    if interrupt.value.get("type") == "tool_approval":
                        resume[interrupt.id] = _show_pending(
                            interrupt.value, store, log_path, context["thread_id"]
                        )
                    else:
                        resume[interrupt.id] = {"type": "approve"}
                payload = Command(resume=resume)
                break
        if resume is None:
            return reply


def chat(log_path: str = DEFAULT_LOG) -> None:
    """Run the staff chat until `exit`; `new` starts a fresh thread."""
    model = get_model()
    store = Store()
    agent = build_agent(model, store, log_path=log_path)
    thread_id = str(uuid4())
    print("QuickBasket copilot. Type 'new' for a new chat, 'exit' to stop.")

    try:
        while True:
            try:
                text = input("You: ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if not text:
                continue
            command = text.lower()
            if command == "exit":
                break
            if command == "new":
                thread_id = str(uuid4())
                print("Started a new chat.")
                continue

            config = _trace_config(thread_id)
            context = {"thread_id": thread_id}
            reply = _run_turn(
                agent,
                {"messages": [HumanMessage(text)]},
                config,
                context,
                store,
                log_path,
            )
            if reply:
                print(f"Copilot: {reply}")
    finally:
        # Export happens in the background; short-lived commands must flush.
        try:
            Client().flush()
        except Exception:
            pass


def logs(last: int | None = None, log_path: str = DEFAULT_LOG) -> None:
    """Print the summary, or the last `last` lines in readable form."""
    path = Path(log_path)
    if last is None:
        for key, value in summarize_logs(path).items():
            print(f"{key}: {value}")
        return

    if not path.exists():
        print("(no log lines)")
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines()[-last:]:
        try:
            line = json.loads(raw_line)
        except json.JSONDecodeError:
            print("(malformed line)")
            continue
        extra = ""
        if "tool" in line:
            extra = f" tool={line['tool']} ok={line.get('ok')}"
        if "rule" in line:
            extra = f" rule={line['rule']}"
        text = str(line.get("text", ""))
        rendered = f"{line.get('time', '')} {line.get('level', '')} {line.get('event', '')}{extra} {text}"
        print(rendered[:500])


def triage(message: str) -> None:
    """Print the six triage fields for one customer message."""
    result = triage_message(message, get_model())
    for key, value in result.model_dump().items():
        print(f"{key}: {value}")


def rebuild_index() -> None:
    """Rebuild the help index and print the page and chunk counts (K5)."""
    outcome = build_index(get_vector_client(), get_embeddings())
    print(f"pages: {outcome['pages']}")
    print(f"chunks: {outcome['chunks']}")


def main(argv: list[str] | None = None) -> None:
    """Parse the `chat` and `logs` commands."""
    parser = argparse.ArgumentParser(prog="copilot")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("chat")
    logs_command = commands.add_parser("logs")
    logs_command.add_argument("--last", type=int, default=None)
    triage_command = commands.add_parser("triage")
    triage_command.add_argument("message")
    commands.add_parser("rebuild-index")
    args = parser.parse_args(argv)

    if args.command == "chat":
        chat()
    elif args.command == "logs":
        logs(last=args.last)
    elif args.command == "triage":
        triage(args.message)
    elif args.command == "rebuild-index":
        rebuild_index()


if __name__ == "__main__":
    main()
