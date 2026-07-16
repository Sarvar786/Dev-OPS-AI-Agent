import subprocess

from server.mcp_app import mcp


def _run_docker(args: list[str], timeout: int = 60) -> str:
    try:
        result = subprocess.run(
            ["docker", *args],
            capture_output=True,
            text=True,
            timeout=timeout,
        )

        output = result.stdout.strip() or result.stderr.strip()

        if result.returncode == 0:
            return output or "Docker command completed successfully."

        return f"Error: {output}"

    except FileNotFoundError:
        return "Error: docker is not installed or not available on PATH."
    except subprocess.TimeoutExpired:
        return f"Error: docker command timed out after {timeout} seconds."
    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def docker_ps(all_containers: bool = False) -> str:
    """
    List Docker containers.
    """

    args = ["ps"]

    if all_containers:
        args.append("--all")

    return _run_docker(args)


@mcp.tool()
def docker_images() -> str:
    """
    List Docker images.
    """

    return _run_docker(["images"])


@mcp.tool()
def docker_logs(container: str, tail: int = 100) -> str:
    """
    Read recent logs from a Docker container.
    """

    if not container.strip():
        return "Error: container is required."

    safe_tail = max(1, min(tail, 1000))

    return _run_docker(["logs", "--tail", str(safe_tail), container], timeout=30)


@mcp.tool()
def docker_inspect(container: str) -> str:
    """
    Inspect a Docker container or image.
    """

    if not container.strip():
        return "Error: container is required."

    return _run_docker(["inspect", container])


@mcp.tool()
def docker_compose_ps() -> str:
    """
    List Docker Compose services for the current project.
    """

    try:
        result = subprocess.run(
            ["docker", "compose", "ps"],
            capture_output=True,
            text=True,
            timeout=60,
        )

        output = result.stdout.strip() or result.stderr.strip()

        if result.returncode == 0:
            return output or "No Docker Compose services found."

        return f"Error: {output}"

    except FileNotFoundError:
        return "Error: docker compose is not installed or not available on PATH."
    except subprocess.TimeoutExpired:
        return "Error: docker compose ps timed out after 60 seconds."
    except Exception as e:
        return f"Error: {e}"
