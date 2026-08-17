# OpsPilot AI: Agentic DevOps Copilot

OpsPilot AI is an MCP-based DevOps assistant that lets you chat with an LLM while it safely uses local tools for Git, shell, file, and Docker workflows. It is built with a FastMCP server and a Python client that communicates over standard I/O.

## Features

- MCP client-server architecture using FastMCP.
- Git tools for status, branches, logs, diffs, staging, committing, remote inspection, and pushing.
- Human-in-the-loop approval before any Git push.
- File tools for listing, reading, writing, and creating directories.
- Shell tools with basic guardrails and timeout protection.
- Docker tools for containers, images, logs, inspect, and Compose status.
- LLM agent loop with short-term memory and direct shortcuts for common DevOps commands.

## Project Structure

```text
.
├── client/
│   ├── agent.py        # Agent loop, shortcuts, memory, approval flow
│   ├── client.py       # CLI chat entry point
│   ├── config.py       # Environment configuration
│   ├── llm.py          # LiteLLM wrapper
│   └── mcp_client.py   # MCP stdio client
├── server/
│   ├── app.py          # MCP server entry point and tool registration
│   ├── mcp_app.py      # FastMCP app instance
│   └── tools/
│       ├── docker_tools.py
│       ├── file_tools.py
│       ├── git_tools.py
│       └── shell_tools.py
├── pyproject.toml
└── uv.lock
```

## Requirements

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- Git
- Docker, optional, only needed for Docker tools
- Groq API key, or another LiteLLM-compatible provider/model

## Setup

Clone the project and install dependencies:

```bash
git clone https://github.com/Sarvar786/Dev-OPS-AI-Agent.git
cd Dev-OPS-AI-Agent
uv sync
```

Create a `.env` file:

```env
GROQ_API_KEY=your_groq_api_key
MODEL=groq/openai/gpt-oss-120b
```

The model is intentionally configured through `.env` so you can change providers or models without editing code.

## Run

```bash
uv run python -m client.client
```

Example prompts:

```text
what is current directory
what is git status
list files
what changed
commit new changes
push to github
```

## GitHub Push Setup

Before the agent can push, the target repository must have a remote and your local Git credentials must have write access.

Check remotes:

```bash
git remote -v
```

Add a GitHub remote if missing:

```bash
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
```

Or use SSH:

```bash
git remote add origin git@github.com:YOUR_USERNAME/YOUR_REPO.git
```

Then make sure normal Git push works:

```bash
git push -u origin master
```

If GitHub returns `403 Permission denied`, fix your GitHub authentication with SSH keys, GitHub CLI, or a Personal Access Token. The agent cannot bypass GitHub permissions.

## Safety

Push operations require explicit approval in the CLI:

```text
Approval required
Tool: git_push
Allow this push? Type 'yes' to continue:
```

Shell commands are executed without `shell=True`, include a timeout, and block dangerous commands such as `rm`, `sudo`, `shutdown`, `reboot`, `mkfs`, and `dd`.

## Packaging Idea

To use the agent from any project directory, expose it as a CLI command in `pyproject.toml`:

```toml
[project.scripts]
devops-ai-agent = "client.client:run"
```

Then install it as a tool:

```bash
uv tool install .
```

After that, run it inside any Git repository:

```bash
cd /path/to/another/project
devops-ai-agent
```

The tools operate on the current working directory, so the agent will manage that project.

## Notes

- LiteLLM may print a model cost-map warning when GitHub metadata cannot be fetched. This is usually non-fatal because LiteLLM falls back to a local backup.
- Keep API keys out of Git. Do not commit `.env`.
- For production packaging, consider renaming generic packages like `client` and `server` to a namespaced package such as `devops_ai_agent`.
