"""Tests for autonomous-coding-agent using a deterministic mock LLM."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from coding_agent import Agent, ToolRegistry
from coding_agent.tools import read_file, write_file, list_dir


class MockLLM:
    """Deterministic LLM: on first call writes hello.txt, then completes."""

    def __init__(self):
        self.calls = []
        self.call_count = 0

    def __call__(self, prompt: str) -> str:
        self.call_count += 1
        self.calls.append(prompt)
        if self.call_count == 1:
            return json.dumps({
                "thought": "Create a greeting file.",
                "tool": "write_file",
                "args": {"path": "hello.txt", "content": "Hello from agent"},
            })
        return json.dumps({
            "thought": "Task is done.",
            "tool": None,
            "args": {},
        })


def test_agent_writes_file_then_completes():
    with tempfile.TemporaryDirectory() as tmp:
        registry = ToolRegistry(tmp)
        registry.register("write_file", lambda **kw: write_file(**kw, workdir=tmp))
        registry.register("read_file", lambda **kw: read_file(**kw, workdir=tmp))
        registry.register("list_dir", lambda **kw: list_dir(**kw, workdir=tmp))

        llm = MockLLM()
        agent = Agent(registry, max_iterations=5)
        message = agent.run("Create hello.txt", llm)

        assert "complete" in message.lower()
        assert llm.call_count == 2
        assert (Path(tmp) / "hello.txt").read_text() == "Hello from agent"
        assert len(agent.steps) == 2
        assert agent.steps[0].tool_name == "write_file"
        assert agent.steps[1].tool_name is None


def test_agent_honors_max_iterations():
    with tempfile.TemporaryDirectory() as tmp:
        registry = ToolRegistry(tmp)
        registry.register("write_file", lambda **kw: write_file(**kw, workdir=tmp))

        class NeverDone:
            def __call__(self, prompt: str) -> str:
                return json.dumps({"thought": "keep going", "tool": "write_file", "args": {"path": "x.txt", "content": "x"}})

        agent = Agent(registry, max_iterations=2)
        message = agent.run("anything", NeverDone())
        assert "Max iterations" in message
        assert len(agent.steps) == 2
