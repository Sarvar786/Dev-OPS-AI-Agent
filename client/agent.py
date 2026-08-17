import inspect
import json
from collections.abc import Awaitable, Callable
from typing import Any

from client.llm import LLM
from client.mcp_client import MCPClient


ApprovalCallback = Callable[[str, dict[str, Any]], bool | Awaitable[bool]]


SYSTEM_PROMPT = """
You are a DevOps AI assistant connected to MCP tools.

Work like a careful ReAct agent:
- inspect the repository before changing Git state;
- use tools for filesystem, shell, Git, and Docker facts;
- when asked to commit, inspect status and diff first, stage the requested files, then create a concise conventional commit message;
- when asked to push, commit first if needed, then request git_push only after the work is ready;
- explain important results in plain language.

Safety rules:
- never invent tool results;
- never run destructive shell commands;
- never call git_push unless the human has approved the push in this session;
- if a request is ambiguous or risky, ask a short clarifying question instead of guessing.
"""


class Agent:
    def __init__(
        self,
        approval_callback: ApprovalCallback | None = None,
        max_steps: int = 6,
        memory_limit: int = 8,
    ):
        self.llm = LLM()
        self.mcp = MCPClient()
        self.approval_callback = approval_callback
        self.max_steps = max_steps
        self.memory_limit = memory_limit
        self.memory: list[dict[str, Any]] = []
        self.pending_action: str | None = None

    async def connect(self):
        await self.mcp.connect()

    async def close(self):
        await self.mcp.close()

    async def execute(self, user_query: str) -> str:
        shortcut_answer = await self._try_shortcut(user_query)

        if shortcut_answer:
            self._remember(user_query, shortcut_answer)
            return shortcut_answer

        tools = await self.mcp.get_tool_schemas()
        messages = self._build_messages(user_query)

        for _ in range(self.max_steps):
            try:
                assistant_message = self.llm.chat(messages, tools=tools)
            except Exception as e:
                answer = f"LLM request failed: {type(e).__name__}: {e}"
                self._remember(user_query, answer)
                return answer

            assistant_dict = self._message_to_dict(assistant_message)
            tool_calls = assistant_dict.get("tool_calls") or []

            messages.append(assistant_dict)

            if not tool_calls:
                answer = assistant_dict.get("content") or ""
                self._track_pending_action(answer)
                self._remember(user_query, answer)
                return answer

            for tool_call in tool_calls:
                tool_result = await self._execute_tool_call(tool_call)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call["id"],
                        "content": self._compact_tool_result(tool_result),
                    }
                )

        answer = "I reached the tool-iteration limit before finishing. Please narrow the request or try again."
        self._remember(user_query, answer)
        return answer

    async def _try_shortcut(self, user_query: str) -> str | None:
        normalized = user_query.strip().lower()

        if normalized in {
            "pwd",
            "current directory",
            "what is current directory",
            "what is the current directory",
            "where am i",
        }:
            return await self._call_text_tool("pwd", {})

        if normalized in {
            "git status",
            "what is git status",
            "what's git status",
            "status",
            "complete status",
            "give complete status",
            "what changed",
            "what are new changes",
            "what are uncommitted changes",
            "what are new changes which didnt commited",
            "what are new changes which didn't committed",
        }:
            return await self._call_text_tool("git_status", {})

        if normalized in {
            "ls",
            "list files",
            "show files",
            "what files are here",
        }:
            return await self._call_text_tool("ls", {"path": "."})

        wants_push = any(
            phrase in normalized
            for phrase in (
                "push to github",
                "push it to github",
                "push the entire folder to github",
                "push entire folder to github",
                "push changes",
                "git push",
            )
        )

        if wants_push:
            return await self._push_current_branch()

        wants_commit = any(
            phrase in normalized
            for phrase in (
                "commit new changes",
                "commit changes",
                "commit this",
                "commit it",
                "yes",
            )
        )

        if normalized == "yes" and self.pending_action != "commit":
            return None

        if not wants_commit:
            return None

        self.pending_action = None
        return await self._commit_current_changes()

    async def _push_current_branch(self) -> str:
        status = await self._call_text_tool("git_status", {})
        outputs = []

        if "Working tree is clean." not in status:
            outputs.append(await self._commit_current_changes())

        remote_info = await self._call_text_tool("git_remote_info", {})
        outputs.append(remote_info)

        approved = await self._approve_push("git_push", {"remote": "origin", "branch": None})

        if not approved:
            outputs.append("Push cancelled: human approval was not granted.")
            return "\n\n".join(outputs)

        push_result = await self._call_text_tool("git_push", {"remote": "origin", "branch": None})
        outputs.append(push_result)

        return "\n\n".join(outputs)

    async def _commit_current_changes(self) -> str:
        status = await self._call_text_tool("git_status", {})

        if "Working tree is clean." in status:
            return "There are no uncommitted changes to commit."

        diff = await self._call_text_tool("git_diff", {"staged": False})
        stage_result = await self._call_text_tool("git_stage", {"paths": []})

        if stage_result.startswith("Error:"):
            return f"I could not stage the changes.\n\n{stage_result}"

        staged_diff = await self._call_text_tool("git_diff", {"staged": True})
        message = self._build_commit_message(status, staged_diff or diff)
        commit_result = await self._call_text_tool("git_commit", {"message": message})

        return "\n\n".join(
            [
                "Commit workflow completed.",
                status,
                stage_result,
                commit_result,
            ]
        )

    def _build_messages(self, user_query: str) -> list[dict[str, Any]]:
        return [
            {"role": "system", "content": SYSTEM_PROMPT},
            *self.memory[-self.memory_limit :],
            {"role": "user", "content": user_query},
        ]

    def _remember(self, user_query: str, answer: str):
        self.memory.extend(
            [
                {"role": "user", "content": user_query},
                {"role": "assistant", "content": answer},
            ]
        )

        if len(self.memory) > self.memory_limit:
            self.memory = self.memory[-self.memory_limit :]

    async def _call_text_tool(self, name: str, arguments: dict[str, Any]) -> str:
        result = await self.mcp.call_tool(name, arguments)
        return result.content[0].text if result.content else ""

    def _track_pending_action(self, answer: str):
        normalized = answer.lower()

        if "would you like" in normalized and "commit" in normalized:
            self.pending_action = "commit"

    @staticmethod
    def _compact_tool_result(result: str, limit: int = 1500) -> str:
        if len(result) <= limit:
            return result

        return result[:limit] + "\n\n[Tool output truncated to reduce LLM token usage.]"

    @staticmethod
    def _build_commit_message(status: str, diff: str) -> str:
        lower_text = f"{status}\n{diff}".lower()

        if "client/agent.py" in lower_text or "client/llm.py" in lower_text:
            return "fix: improve llm tool workflow"

        if "server/tools/git_tools.py" in lower_text:
            return "feat: add git workflow tools"

        if "server/tools/docker_tools.py" in lower_text:
            return "feat: add docker mcp tools"

        return "chore: update project files"

    async def _execute_tool_call(self, tool_call: dict[str, Any]) -> str:
        function = tool_call.get("function", {})
        name = function.get("name")
        arguments = self._parse_arguments(function.get("arguments"))

        if name == "git_push":
            approved = await self._approve_push(name, arguments)

            if not approved:
                return "Push cancelled: human approval was not granted."

        try:
            result = await self.mcp.call_tool(name, arguments)
            return result.content[0].text if result.content else ""
        except Exception as e:
            return f"Tool error from {name}: {e}"

    async def _approve_push(self, tool_name: str, arguments: dict[str, Any]) -> bool:
        if not self.approval_callback:
            return False

        result = self.approval_callback(tool_name, arguments)

        if inspect.isawaitable(result):
            return bool(await result)

        return bool(result)

    @staticmethod
    def _parse_arguments(raw_arguments: Any) -> dict[str, Any]:
        if isinstance(raw_arguments, dict):
            return raw_arguments

        if not raw_arguments:
            return {}

        try:
            return json.loads(raw_arguments)
        except json.JSONDecodeError:
            return {}

    @staticmethod
    def _message_to_dict(message: Any) -> dict[str, Any]:
        if hasattr(message, "model_dump"):
            raw_data = message.model_dump(exclude_none=True)
        elif isinstance(message, dict):
            raw_data = dict(message)
        else:
            raw_data = {
                "role": getattr(message, "role", "assistant"),
                "content": getattr(message, "content", ""),
            }

            tool_calls = getattr(message, "tool_calls", None)

            if tool_calls:
                raw_data["tool_calls"] = tool_calls

        data = {
            "role": raw_data.get("role", "assistant"),
            "content": raw_data.get("content") or "",
        }

        tool_calls = raw_data.get("tool_calls") or []

        if tool_calls:
            data["tool_calls"] = [
                Agent._normalize_tool_call(tool_call)
                for tool_call in tool_calls
            ]

            if not data["content"]:
                data["content"] = None

        return data

    @staticmethod
    def _normalize_tool_call(tool_call: Any) -> dict[str, Any]:
        if hasattr(tool_call, "model_dump"):
            tool_call = tool_call.model_dump(exclude_none=True)
        elif not isinstance(tool_call, dict):
            tool_call = dict(tool_call)

        function = tool_call.get("function", {})

        if hasattr(function, "model_dump"):
            function = function.model_dump(exclude_none=True)

        return {
            "id": tool_call.get("id"),
            "type": tool_call.get("type", "function"),
            "function": {
                "name": function.get("name"),
                "arguments": function.get("arguments") or "{}",
            },
        }
