"""The chat stream reports model failures instead of going blank."""

import json
import sys
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))


class _FailingGraph:
    """Stands in for the chat graph; fails the way a rejected key does."""

    async def astream_events(self, *_args, **_kwargs):
        raise RuntimeError("Error code: 401 - Missing Authentication header")
        yield  # pragma: no cover - makes this an async generator


def _events(text: str) -> list[dict]:
    return [json.loads(line[6:]) for line in text.splitlines() if line.startswith("data: ")]


def test_a_model_error_arrives_as_an_error_event(monkeypatch):
    import agent.chat_graph as chat_graph

    monkeypatch.setattr(chat_graph, "create_chat_graph", lambda **_: _FailingGraph())
    from main import app

    res = TestClient(app).post("/api/chat", json={"messages": [{"role": "user", "content": "hi"}], "api_key": "sk-or-x"})
    events = _events(res.text)
    assert events == [{"type": "error", "message": "Error code: 401 - Missing Authentication header"}]
