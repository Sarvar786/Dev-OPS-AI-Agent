import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class MCPClient:
    def __init__(self):
        self.server_params = StdioServerParameters(
            command=sys.executable,
            args=[
                "-B",
                "-m",
                "server.app",
            ],
            cwd=str(Path.cwd()),
            env={
                **os.environ,
                "PYTHONDONTWRITEBYTECODE": "1",
            },
        )

        self._stdio = None
        self._session_ctx = None
        self.session = None

    async def connect(self):
        """
        Start the MCP server and connect to it.
        """

        self._stdio = stdio_client(self.server_params)

        read_stream, write_stream = await self._stdio.__aenter__()

        self._session_ctx = ClientSession(
            read_stream,
            write_stream,
        )

        self.session = await self._session_ctx.__aenter__()

        await self.session.initialize()

    async def list_tools(self):
        return await self.session.list_tools()

    async def call_tool(self, tool_name: str, arguments: dict):
        return await self.session.call_tool(
            tool_name,
            arguments=arguments,
        )

    async def close(self):
        if self._session_ctx:
            await self._session_ctx.__aexit__(None, None, None)

        if self._stdio:
            await self._stdio.__aexit__(None, None, None)
    
    async def get_tool_schemas(self):
        """
        Convert MCP tools into OpenAI tool schemas.
        """

        response = await self.list_tools()

        schemas = []

        for tool in response.tools:

            schemas.append(
                {
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description or "",
                        "parameters": tool.inputSchema,
                    },
                }
            )

        return schemas
