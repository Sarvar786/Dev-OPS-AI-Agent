import shlex
import subprocess
from pathlib import Path

from server.mcp_app import mcp


@mcp.tool()
def pwd() -> str:
    """
    Return the current working directory.
    """
    return str(Path.cwd())


@mcp.tool()
def ls(path: str = ".") -> str:
    """
    List files in a directory.
    """
    try:
        directory = Path(path)

        if not directory.exists():
            return "Directory does not exist."

        items = []

        for item in sorted(directory.iterdir()):
            prefix = "[DIR]" if item.is_dir() else "[FILE]"
            items.append(f"{prefix:<6} {item.name}")

        return "\n".join(items)

    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def run_command(command: str) -> str:
    """
    Execute a safe shell command.
    """

    blocked = [
        "rm",
        "sudo",
        "shutdown",
        "reboot",
        "mkfs",
        "dd",
        "poweroff",
        "init",
        "chmod",
        "chown",
    ]

    try:
        args = shlex.split(command)
    except ValueError as e:
        return f"Invalid command: {e}"

    if not args:
        return "No command provided."

    first = Path(args[0]).name

    if first in blocked:
        return f"Blocked command: {first}"

    try:
        result = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=60,
        )

        if result.returncode == 0:
            return result.stdout.strip() or "Command completed successfully."

        return result.stderr.strip() or result.stdout.strip()

    except subprocess.TimeoutExpired:
        return "Command timed out after 60 seconds."
    except Exception as e:
        return str(e)
