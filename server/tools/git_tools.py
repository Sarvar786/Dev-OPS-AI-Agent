from pathlib import Path
from typing import Sequence

from git import Repo, InvalidGitRepositoryError

from server.mcp_app import mcp

def get_repo() -> Repo:
    """
    Return the current Git repository.
    """
    try:
        return Repo(Path.cwd(), search_parent_directories=True)
    except InvalidGitRepositoryError:
        raise Exception("Current directory is not a Git repository.")


def _normalize_paths(paths: Sequence[str] | None) -> list[str]:
    if not paths:
        return []

    normalized = []

    for path in paths:
        candidate = str(Path(path))

        if candidate.startswith(".."):
            raise ValueError("Parent directory paths are not allowed.")

        normalized.append(candidate)

    return normalized


@mcp.tool()
def git_status() -> str:
    """
    Show the current Git status.
    """

    try:
        repo = get_repo()

        output = []

        output.append(f"Current Branch : {repo.active_branch.name}")

        staged = [item.a_path for item in repo.index.diff("HEAD")]
        changed = [item.a_path for item in repo.index.diff(None)]
        untracked = repo.untracked_files

        if staged:
            output.append("\nStaged Files:")
            output.extend(staged)

        if changed:
            output.append("\nModified Files:")
            output.extend(changed)

        if untracked:
            output.append("\nUntracked Files:")
            output.extend(untracked)

        if not staged and not changed and not untracked:
            output.append("\nWorking tree is clean.")

        return "\n".join(output)

    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def git_branch() -> str:
    """
    Return the current Git branch.
    """

    try:
        repo = get_repo()
        return repo.active_branch.name

    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def git_branches() -> str:
    """
    List all local Git branches.
    """

    try:
        repo = get_repo()

        current = repo.active_branch.name

        branches = []

        for branch in repo.branches:

            if branch.name == current:
                branches.append(f"* {branch.name}")
            else:
                branches.append(f"  {branch.name}")

        return "\n".join(branches)

    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def git_log(n: int = 5) -> str:
    """
    Return the latest n commits.
    """

    try:
        repo = get_repo()

        if not repo.head.is_valid():
            return "Repository has no commits."

        commits = list(repo.iter_commits(max_count=n))

        output = []

        for commit in commits:

            output.append(
                f"{commit.hexsha[:7]} | "
                f"{commit.author.name} | "
                f"{commit.message.strip()}"
            )

        return "\n".join(output)

    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def git_diff(staged: bool = False, path: str | None = None) -> str:
    """
    Show the current Git diff. Set staged=true for staged changes.
    """

    try:
        repo = get_repo()
        args = ["--cached"] if staged else []

        if path:
            args.extend(["--", path])

        diff = repo.git.diff(*args)

        return diff or "No diff."

    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def git_stage(paths: list[str] | None = None) -> str:
    """
    Stage selected paths. If paths is empty, stage all changes.
    """

    try:
        repo = get_repo()
        normalized = _normalize_paths(paths)

        if normalized:
            repo.git.add("--", *normalized)
            return "Staged:\n" + "\n".join(normalized)

        repo.git.add(A=True)
        return "Staged all changes."

    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def git_unstage(paths: list[str] | None = None) -> str:
    """
    Unstage selected paths. If paths is empty, unstage all changes.
    """

    try:
        repo = get_repo()
        normalized = _normalize_paths(paths)

        if normalized:
            repo.git.restore("--staged", "--", *normalized)
            return "Unstaged:\n" + "\n".join(normalized)

        repo.git.restore("--staged", ".")
        return "Unstaged all changes."

    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def git_commit(message: str) -> str:
    """
    Commit staged changes with the provided commit message.
    """

    try:
        repo = get_repo()

        if not message or not message.strip():
            return "Error: commit message is required."

        if not repo.index.diff("HEAD"):
            return "No staged changes to commit."

        commit = repo.index.commit(message.strip())

        return f"Committed {commit.hexsha[:7]}: {commit.message.strip()}"

    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def git_remote_info() -> str:
    """
    Show current branch, tracking branch, and configured remotes.
    """

    try:
        repo = get_repo()
        branch = repo.active_branch
        tracking = branch.tracking_branch()

        output = [
            f"Current Branch : {branch.name}",
            f"Tracking Branch: {tracking.name if tracking else 'None'}",
            "",
            "Remotes:",
        ]

        for remote in repo.remotes:
            urls = list(remote.urls)
            output.append(f"{remote.name}: {', '.join(urls) if urls else 'No URL'}")

        return "\n".join(output)

    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def git_push(remote: str = "origin", branch: str | None = None) -> str:
    """
    Push commits to a Git remote. This tool must only be called after human approval.
    """

    try:
        repo = get_repo()
        target_branch = branch or repo.active_branch.name

        if remote not in [item.name for item in repo.remotes]:
            return f"Error: remote '{remote}' does not exist."

        result = repo.git.push(remote, target_branch)

        return result or f"Pushed {target_branch} to {remote}."

    except Exception as e:
        return f"Error: {e}"
