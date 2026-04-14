"""Autonomous Coding Agent — minimal scaffold.

A task-driven agent that uses tools (read_file, write_file, list_dir) to
modify a workspace until the task is complete. Works offline with a mock
LLM provider; swap in a real provider for live use.
"""

from .agent import Agent, AgentStep, ToolResult
from .tools import ToolRegistry, read_file, write_file, list_dir

__all__ = ["Agent", "AgentStep", "ToolResult", "ToolRegistry", "read_file", "write_file", "list_dir"]
__version__ = "0.1.0"
