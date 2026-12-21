"""Scriptable fake chat model for offline tests.

It returns replies written in advance, records every message list it receives,
and works with ``create_agent``. It never calls the network.
"""

from __future__ import annotations

from typing import Any, Sequence

from langchain_core.callbacks import (
    AsyncCallbackManagerForLLMRun,
    CallbackManagerForLLMRun,
)
from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field, PrivateAttr
from qdrant_client import QdrantClient


class _FakeStructuredOutput:
    """Runnable that returns scripted objects instead of model messages."""

    def __init__(self, model: FakeChatModel, schema: Any) -> None:
        self.model = model
        self.schema = schema

    def _record(self, messages: Any) -> None:
        if isinstance(messages, str):
            self.model.calls.append([messages])
        else:
            self.model.calls.append(list(messages))

    def _next(self) -> Any:
        index = self.model._structured_index[0]
        self.model._structured_index[0] += 1
        if not self.model.structured or index >= len(self.model.structured):
            return None
        return self.model.structured[index]

    def invoke(self, messages: Any, config: Any = None, **kwargs: Any) -> Any:
        """Return the next scripted structured object."""
        self._record(messages)
        return self._next()

    async def ainvoke(self, messages: Any, config: Any = None, **kwargs: Any) -> Any:
        """Async form of :meth:`invoke`."""
        return self.invoke(messages, config, **kwargs)

    def batch(self, inputs: Sequence[Any], config: Any = None, **kwargs: Any) -> list[Any]:
        """Return one scripted object per input."""
        return [self.invoke(item, config, **kwargs) for item in inputs]


class FakeChatModel(BaseChatModel):
    """A chat model driven by a script instead of the network.

    ``script`` entries may be text, a message, or a dict describing a tool
    call. ``structured`` entries are returned by ``with_structured_output``.
    """

    script: list[Any] = Field(default_factory=list)
    structured: list[Any] = Field(default_factory=list)
    calls: list[list[Any]] = Field(default_factory=list, exclude=True)
    bound_tools: list[Any] = Field(default_factory=list, exclude=True)

    _script_index: list[int] = PrivateAttr(default_factory=lambda: [0])
    _structured_index: list[int] = PrivateAttr(default_factory=lambda: [0])

    @property
    def _llm_type(self) -> str:
        """Identifier used by LangChain for this fake model."""
        return "scripted-fake"

    def bind_tools(self, tools: Sequence[Any], **kwargs: Any) -> FakeChatModel:
        """Record the tools and return the same fake for the agent to call."""
        self.bound_tools = list(tools)
        return self

    def with_structured_output(self, schema: Any, **kwargs: Any) -> _FakeStructuredOutput:
        """Return a runnable that yields the scripted structured objects."""
        return _FakeStructuredOutput(self, schema)

    def _record(self, messages: Any) -> None:
        """Keep a shallow copy of every message list the model receives."""
        self.calls.append(list(messages))

    def _next(self) -> int:
        """Advance and return the script position."""
        index = self._script_index[0]
        self._script_index[0] += 1
        return index

    @staticmethod
    def _tool_call(entry: Any, index: int, position: int) -> dict[str, Any]:
        """Build one tool-call payload from a script entry."""
        if isinstance(entry, str):
            name, args = entry, {}
        elif isinstance(entry, tuple):
            name, args = entry[0], entry[1] if len(entry) > 1 else {}
        else:
            name = entry.get("tool", entry.get("name", ""))
            args = entry.get("args", {})
        return {
            "name": name,
            "args": args,
            "id": f"call_{index}_{position}",
            "type": "tool_call",
        }

    def _message(self, script: Any, index: int) -> AIMessage:
        """Turn one script entry into an AI message."""
        if isinstance(script, BaseMessage):
            return script
        if script is None:
            return AIMessage(content="")
        if isinstance(script, str):
            return AIMessage(content=script)
        if isinstance(script, dict):
            if "tool_calls" in script:
                calls = [
                    self._tool_call(item, index, position)
                    for position, item in enumerate(script["tool_calls"])
                ]
                return AIMessage(content=script.get("content", ""), tool_calls=calls)
            if "tool" in script or "name" in script:
                call = self._tool_call(script, index, 0)
                return AIMessage(content=script.get("content", ""), tool_calls=[call])
            return AIMessage(content=script.get("text", script.get("content", "")))
        if isinstance(script, tuple) and script and isinstance(script[0], str):
            call = self._tool_call(script, index, 0)
            return AIMessage(content="", tool_calls=[call])
        raise ValueError(f"Unsupported fake script entry: {script!r}")

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        """Return the next scripted reply and record the messages."""
        self._record(messages)
        index = self._next()
        if not self.script or index >= len(self.script):
            message = AIMessage(content="")
        else:
            message = self._message(self.script[index], index)
        return ChatResult(generations=[ChatGeneration(message=message)])

    async def _agenerate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: AsyncCallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        """Async form of :meth:`_generate`."""
        return self._generate(messages, stop=stop, **kwargs)


ScriptedFakeChatModel = FakeChatModel


def fake_embeddings() -> DeterministicFakeEmbedding:
    """Return LangChain's deterministic fake embeddings for offline tests."""
    return DeterministicFakeEmbedding(size=64)


def memory_qdrant() -> QdrantClient:
    """Return an in-memory Qdrant client for offline tests."""
    return QdrantClient(":memory:")


class FakeTicketDesk:
    """Minimal ticket desk for Feature 5 tool wiring tests."""

    def __init__(self) -> None:
        self.tickets: list[dict[str, Any]] = []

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
    ) -> dict[str, Any]:
        """Create one ticket for the given customer."""
        ticket_id = f"T-{len(self.tickets) + 1:04d}"
        self.tickets.append(
            {
                "ticket_id": ticket_id,
                "customer_id": customer_id,
                "reason": reason,
                "summary": summary,
                "status": "open",
                "priority": priority or "normal",
                "order_id": order_id,
                "staff_reply": "",
                "refund": refund,
            }
        )
        return {"ok": True, "ticket_id": ticket_id, "status": "open", "existing": False}

    def for_customer(self, customer_id: str) -> list[dict[str, Any]]:
        """Return only the customer's public ticket fields."""
        keys = ("ticket_id", "status", "summary", "order_id", "staff_reply")
        return [
            {key: ticket[key] for key in keys}
            for ticket in self.tickets
            if ticket["customer_id"] == customer_id
        ]

    def get(self, ticket_id: str) -> dict[str, Any] | None:
        """Return one ticket by number, or None."""
        return next((ticket for ticket in self.tickets if ticket["ticket_id"] == ticket_id), None)


class FakeHelpSearch:
    """Minimal help search that can also simulate an unreachable help centre."""

    def __init__(
        self,
        response: dict[str, Any] | None = None,
        error: str | None = None,
    ) -> None:
        self.response = response or {
            "found": True,
            "results": [
                {
                    "text": "Approved refunds reach you in 3 to 5 working days.",
                    "source": "Refund policy › How refunds are paid",
                    "file": "07-refund-policy.md",
                    "score": 0.9,
                }
            ],
            "error": None,
        }
        self.error = error
        self.queries: list[str] = []

    def search(self, query: str) -> dict[str, Any]:
        """Record the query and return the scripted response, or raise."""
        self.queries.append(query)
        if self.error:
            raise RuntimeError(self.error)
        return self.response
