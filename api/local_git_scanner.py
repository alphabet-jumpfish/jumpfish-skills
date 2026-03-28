from __future__ import annotations

from pathlib import Path

from .git_scanner import scan_git_status


IGNORED_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "__pycache__",
    "node_modules",
    ".venv",
    "venv",
    "dist",
    "build",
}


def scan_git_projects(scan_roots: list[Path], max_depth: int = 4) -> dict:
    projects = []
    seen = set()

    for root in scan_roots:
        resolved_root = root.expanduser().resolve()
        if not resolved_root.exists() or not resolved_root.is_dir():
            continue

        for repo_root in _discover_git_repos(resolved_root, max_depth=max_depth):
            repo_key = str(repo_root)
            if repo_key in seen:
                continue
            seen.add(repo_key)

            status = scan_git_status(repo_root)
            projects.append(
                {
                    "name": repo_root.name,
                    "path": str(repo_root),
                    "root_group": str(resolved_root),
                    "status": status,
                }
            )

    projects.sort(key=lambda item: item["path"])
    clean_count = sum(1 for item in projects if item["status"]["status"] == "clean")
    dirty_count = sum(1 for item in projects if item["status"]["status"] == "dirty")

    return {
        "total_projects": len(projects),
        "clean_projects": clean_count,
        "dirty_projects": dirty_count,
        "projects": projects,
    }


def is_allowed_git_repo(repo_root: Path, scan_roots: list[Path]) -> bool:
    resolved_repo = repo_root.expanduser().resolve()
    for root in scan_roots:
        resolved_root = root.expanduser().resolve()
        try:
            resolved_repo.relative_to(resolved_root)
            return (resolved_repo / ".git").exists()
        except ValueError:
            continue
    return False


def _discover_git_repos(root: Path, max_depth: int) -> list[Path]:
    repos = []
    queue = [(root, 0)]

    while queue:
        current, depth = queue.pop(0)
        if (current / ".git").is_dir():
            repos.append(current)
            continue

        if depth >= max_depth:
            continue

        try:
            child_dirs = sorted(
                child for child in current.iterdir() if child.is_dir() and child.name not in IGNORED_DIRS
            )
        except OSError:
            continue

        for child in child_dirs:
            queue.append((child, depth + 1))

    return repos
