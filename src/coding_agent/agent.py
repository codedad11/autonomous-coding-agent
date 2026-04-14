"""Agent loop: LLM proposes tool calls, agent executes them, iterates until done."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from .tools import ToolRegistry, ToolResult


@dataclass
class AgentStep:
    iteration: int
    thought: str
    tool_name: str | None
    tool_args: dict[str, Any]
    result: ToolResult | None


@dataclass
class Agent:
    registry: ToolRegistry
    max_iterations: int = 10
    steps: list[AgentStep] = field(default_factory=list)

    def run(self, task: str, llm_complete: callable) -> str:
        """Run the agent loop until the LLM signals completion or max_iterations."""
        context = f"Task: {task}\nWorkdir: {self.registry.workdir}\n"
        for i in range(1, self.max_iterations + 1):
            prompt = (
                context
                + "\nYou are a coding agent. You have these tools: read_file, write_file, list_dir.\n"
                "Respond with JSON only: {\"thought\": ..., \"tool\": <name|null>, \"args\": {...}}\n"
                'Use "tool": null when the task is complete.\n'
                f"Iteration {i}/{self.max_iterations}.\n"
            )
            raw = llm_complete(prompt)
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                # Try to extract JSON from markdown fences
                start = raw.find("{")
                end = raw.rfind("}")
                if start == -1 or end == -1:
                    raise
                parsed = json.loads(raw[start : end + 1])

            thought = parsed.get("thought", "")
            tool_name = parsed.get("tool")
            args = parsed.get("args", {})

            result = None
            if tool_name is not None:
                result = self.registry.call(tool_name, **args)
                context += f"\nTool {tool_name} result: {result.output}\n"
                if result.error:
                    context += f"Error: {result.error}\n"

            self.steps.append(
                AgentStep(iteration=i, thought=thought, tool_name=tool_name, tool_args=args, result=result)
            )

            if tool_name is None:
                return f"Task complete after {i} iteration(s). Steps: {len(self.steps)}"

        return f"Max iterations ({self.max_iterations}) reached. Steps: {len(self.steps)}"
