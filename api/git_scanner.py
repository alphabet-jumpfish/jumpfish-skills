from __future__ import annotations

import subprocess
from pathlib import Path


def scan_git_status(repo_root: Path) -> dict:
    resolved_root = repo_root.expanduser().resolve()

    try:
        branch_result = _run_git_command(
            ["git", "status", "--porcelain=v1", "-b"],
            cwd=resolved_root,
        )
    except subprocess.CalledProcessError:
        return {
            "available": False,
            "status": "not-a-repo",
            "branch": None,
            "upstream": None,
            "ahead": 0,
            "behind": 0,
            "staged": 0,
            "unstaged": 0,
            "untracked": 0,
            "total_changes": 0,
            "repo_root": str(resolved_root),
            "message": "当前路径不是 Git 仓库。",
        }

    lines = branch_result.stdout.splitlines()
    branch_line = lines[0] if lines else "## unknown"
    entries = lines[1:]

    branch, upstream, ahead, behind = _parse_branch_line(branch_line)
    staged, unstaged, untracked = _parse_change_entries(entries)
    total_changes = len(entries)
    status = "clean" if total_changes == 0 else "dirty"

    if total_changes == 0:
        message = "当前工作区干净，没有待处理变更。"
    else:
        message = (
            f"当前有 {total_changes} 条待处理变更，"
            f"暂存 {staged} 条，未暂存 {unstaged} 条，未跟踪 {untracked} 条。"
        )

    return {
        "available": True,
        "status": status,
        "branch": branch,
        "upstream": upstream,
        "ahead": ahead,
        "behind": behind,
        "staged": staged,
        "unstaged": unstaged,
        "untracked": untracked,
        "total_changes": total_changes,
        "repo_root": str(resolved_root),
        "message": message,
    }


def sync_git_repo(repo_root: Path) -> dict:
    resolved_root = repo_root.expanduser().resolve()
    status = scan_git_status(resolved_root)

    if not status["available"]:
        return {
            "success": False,
            "action": "git-sync",
            "status": status,
            "message": status["message"],
        }

    if status["total_changes"] > 0:
        return {
            "success": False,
            "action": "git-sync",
            "status": status,
            "message": "工作区存在未提交变更，已跳过 Git 同步。请先提交或清理变更。",
        }

    if not status["upstream"]:
        return {
            "success": False,
            "action": "git-sync",
            "status": status,
            "message": "当前分支没有上游分支，无法执行 Git 同步。",
        }

    try:
        fetch_result = _run_git_command(
            ["git", "fetch", "--all", "--prune"],
            cwd=resolved_root,
        )
        pull_result = _run_git_command(
            ["git", "pull", "--ff-only"],
            cwd=resolved_root,
        )
    except subprocess.CalledProcessError as exc:
        error_message = exc.stderr.strip() or exc.stdout.strip() or "Git 同步失败。"
        return {
            "success": False,
            "action": "git-sync",
            "status": scan_git_status(resolved_root),
            "message": error_message,
        }

    refreshed_status = scan_git_status(resolved_root)
    output = "\n".join(
        part.strip()
        for part in [fetch_result.stdout, pull_result.stdout]
        if part and part.strip()
    )
    return {
        "success": True,
        "action": "git-sync",
        "status": refreshed_status,
        "message": output or "Git 同步完成。",
    }


def _run_git_command(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args,
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    )


def _parse_branch_line(branch_line: str) -> tuple[str | None, str | None, int, int]:
    content = branch_line.removeprefix("## ").strip()
    ahead = 0
    behind = 0

    relation_part = None
    if " [" in content:
        content, relation_part = content.split(" [", 1)
        relation_part = relation_part.rstrip("]")

    if "..." in content:
        branch, upstream = content.split("...", 1)
    else:
        branch = content
        upstream = None

    if relation_part:
        for item in relation_part.split(", "):
            if item.startswith("ahead "):
                ahead = int(item.removeprefix("ahead "))
            elif item.startswith("behind "):
                behind = int(item.removeprefix("behind "))

    branch = None if branch == "HEAD (no branch)" else branch
    return branch, upstream, ahead, behind


def _parse_change_entries(entries: list[str]) -> tuple[int, int, int]:
    staged = 0
    unstaged = 0
    untracked = 0

    for entry in entries:
        if entry.startswith("??"):
            untracked += 1
            continue

        x_status = entry[0]
        y_status = entry[1]

        if x_status != " ":
            staged += 1
        if y_status != " ":
            unstaged += 1

    return staged, unstaged, untracked
