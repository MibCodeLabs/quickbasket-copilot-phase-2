"""Offline tests for LangSmith tracing settings and wiring (bonus 5)."""

from __future__ import annotations

import re
from pathlib import Path

from copilot.agent import _trace_config

ROOT = Path(__file__).resolve().parents[1]


def _read(relative: str) -> str:
    """Read a project file as text."""
    return (ROOT / relative).read_text(encoding="utf-8")


def test_env_example_has_tracing_settings() -> None:
    """The settings example lists every non-secret tracing setting."""
    text = _read(".env.example")
    for setting in (
        "LANGSMITH_TRACING=true",
        "LANGSMITH_API_KEY=",
        "LANGSMITH_ENDPOINT=https://aws.api.smith.langchain.com",
        "LANGSMITH_AGENT_ID=quickbasket",
        "LANGSMITH_AGENT_ENVIRONMENT=local",
    ):
        assert setting in text


def test_no_legacy_project_vars_in_example() -> None:
    """Legacy project and session variables are not assigned in the example."""
    text = _read(".env.example")
    for name in (
        "LANGSMITH_PROJECT",
        "LANGCHAIN_PROJECT",
        "LANGCHAIN_SESSION",
    ):
        assert not re.search(rf"^{name}=", text, re.MULTILINE)


def test_trace_config_has_thread_metadata() -> None:
    """Every run carries the chat ID in both config and metadata."""
    config = _trace_config("t-42")
    assert config["configurable"]["thread_id"] == "t-42"
    assert config["metadata"]["thread_id"] == "t-42"


def test_cli_and_api_flush_traces() -> None:
    """Short-lived commands flush so the last traces are not lost."""
    assert "flush(" in _read("copilot/cli.py")
    assert "flush(" in _read("copilot/api.py")


def test_source_has_no_key_or_endpoint_secret() -> None:
    """No committed source file contains a key or key pattern."""
    for relative in (
        "copilot/config.py",
        "copilot/agent.py",
        "copilot/cli.py",
        "copilot/api.py",
        "copilot/logs.py",
        "copilot/safety.py",
        "copilot/store.py",
        "copilot/triage.py",
    ):
        text = _read(relative)
        assert "AIza" not in text
        assert "GOOGLE_API_KEY=" not in text


def test_readme_documents_tracing_settings() -> None:
    """The README explains the LangSmith settings."""
    text = _read("README.md")
    assert "LangSmith" in text
    assert "LANGSMITH_AGENT_ID" in text
