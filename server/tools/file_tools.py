from pathlib import Path

from server.mcp_app import mcp


@mcp.tool()
def list_files(path: str = ".") -> str:
    """
    List all files and directories.
    """

    try:

        directory = Path(path)

        if not directory.exists():
            return "Directory does not exist."

        output = []

        for item in sorted(directory.iterdir()):

            if item.is_dir():
                output.append(f"[DIR]  {item.name}")

            else:
                output.append(f"[FILE] {item.name}")

        return "\n".join(output)

    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def read_file(path: str) -> str:
    """
    Read a text file.
    """

    try:

        return Path(path).read_text()

    except Exception as e:

        return f"Error: {e}"


@mcp.tool()
def write_file(path: str, content: str) -> str:
    """
    Write content to a file.
    """

    try:

        Path(path).write_text(content)

        return "File written successfully."

    except Exception as e:

        return f"Error: {e}"


@mcp.tool()
def create_directory(path: str) -> str:
    """
    Create a directory.
    """

    try:

        Path(path).mkdir(parents=True, exist_ok=True)

        return "Directory created."

    except Exception as e:

        return f"Error: {e}"