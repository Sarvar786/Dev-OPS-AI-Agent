"""
Main entry point for the MCP Server.
Importing tool modules automatically registers them
because they are decorated with @mcp.tool().
"""

from server.mcp_app import mcp

# Register Git tools
import server.tools.git_tools

# Register File tools
import server.tools.file_tools

# Register Shell tools
import server.tools.shell_tools

# Register Docker tools
import server.tools.docker_tools

if __name__ == "__main__":
    mcp.run()

