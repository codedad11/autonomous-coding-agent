"""Built-in tools for the coding agent."""

from __future__ import annotations

import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class ToolResult:
    ok: bool
    output: str
    error: str | None = None


class ToolRegistry:
    """Registers and dispatches tools by name."""

    def __init__(self, workdir: str | Path):
        self.workdir = Path(workdir).resolve()
        self._tools: dict[str, callable] = {}
        self.history: list[dict] = []

    def register(self, name: str, fn: callable) -> None:
        self._tools[name] = fn

    def call(self, name: str, **kwargs: Any) -> ToolResult:
        self.history.append({"tool": name, "args": kwargs})
        if name not in self._tools:
            return ToolResult(ok=False, output="", error=f"Unknown tool: {name}")
        try:
            result = self._tools[name](**kwargs)
            if isinstance(result, ToolResult):
                return result
            return ToolResult(ok=True, output=str(result))
        except Exception as exc:  # noqa: BLE001
            return ToolResult(ok=False, output="", error=str(exc))


def _safe_path(workdir: Path, path: str) -> Path:
    """Resolve a path strictly inside workdir (prevents traversal)."""
    target = (workdir / path).resolve()
    if workdir not in target.parents and target != workdir:
        raise ValueError(f"Path escapes workdir: {path}")
    return target


def read_file(path: str, workdir: str | Path = ".") -> ToolResult:
    """Read a file inside the workdir."""
    target = _safe_path(Path(workdir).resolve(), path)
    if not target.exists():
        return ToolResult(ok=False, output="", error=f"File not found: {path}")
    return ToolResult(ok=True, output=target.read_text(encoding="utf-8"))


def write_file(path: str, content: str, workdir: str | Path = ".") -> ToolResult:
    """Write a file inside the workdir."""
    target = _safe_path(Path(workdir).resolve(), path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return ToolResult(ok=True, output=f"Wrote {target}")


def list_dir(path: str = ".", workdir: str | Path = ".") -> ToolResult:
    """List files inside a directory in the workdir."""
    target = _safe_path(Path(workdir).resolve(), path)
    if not target.exists():
        return ToolResult(ok=False, output="", error=f"Directory not found: {path}")
    entries = [p.name + ("/" if p.is_dir() else "") for p in sorted(target.iterdir())]
    return ToolResult(ok=True, output="\n".join(entries) if entries else "(empty)")


def run_shell(command: str, workdir: str | Path = ".") -> ToolResult:
    """Run a shell command inside the workdir (sandboxed to workdir cwd)."""
    try:
        proc = subprocess.run(
            command,
            shell=True,
            cwd=str(Path(workdir).resolve()),
            capture_output=True,
            text=True,
            timeout=30,
        )
        output = proc.stdout
        if proc.stderr:
            output += "\nSTDERR:\n" + proc.stderr
        return ToolResult(ok=proc.returncode == 0, output=output, error=None if proc.returncode == 0 else str(proc.returncode))
    except Exception as exc:  # noqa: BLE001
        return ToolResult(ok=False, output="", error=str(exc))
