# autonomous-coding-agent

Minimal autonomous coding agent: plans edits, runs filesystem tools, and iterates until a task is complete.

> Pilot project — offline-first with a deterministic mock LLM. No API key required to run the tests.

## How it works

1. `Agent.run(task, llm_complete)` builds a prompt describing the task and available tools.
2. The LLM returns JSON: `{thought, tool, args}`.
3. The agent dispatches the tool (`read_file`, `write_file`, `list_dir`) inside a sandboxed workdir.
4. Results are fed back into the context; the loop repeats until the LLM returns `tool: null` or `max_iterations` is reached.

## Install

```bash
pip install -e .
```

## Run the demo

```python
from coding_agent import Agent, ToolRegistry
from coding_agent.tools import write_file

registry = AgentRegistry("./workspace")
registry.register("write_file", lambda **kw: write_file(**kw, workdir="./workspace"))

def mock_llm(prompt):
    # First call: write a file; second: complete
    ...

agent = Agent(registry)
agent.run("Create a file called hello.txt", mock_llm)
```

## Tests

```bash
pip install pytest
pytest
```

## Roadmap

- Real LLM provider adapter (OpenAI / Anthropic / Ollama)
- Code execution tool (`run_shell`) with sandboxing
- Multi-file edit planning and diff review
- Git integration (commit changes on completion)
