from __future__ import annotations

from pathlib import Path
from shutil import which

from .scanner import scan_skill_trees


def scan_available_tools(tool_candidates: list[dict]) -> list[dict]:
    available_tools = []

    for candidate in tool_candidates:
        command = candidate["command"]
        executable = which(command)
        if not executable:
            continue

        available_tools.append(
            {
                "name": candidate["name"],
                "command": command,
                "path": executable,
            }
        )

    return available_tools


def scan_tool_coverage(tool_skill_roots: list[dict]) -> list[dict]:
    coverage = []

    for tool in tool_skill_roots:
        roots = [Path(root) for root in tool["roots"]]
        scan_result = scan_skill_trees(roots)
        coverage.append(
            {
                "name": tool["name"],
                "value": scan_result["total_skills"],
                "root_count": scan_result["total_roots"],
                "roots": [str(root) for root in roots],
            }
        )

    max_value = max((item["value"] for item in coverage), default=0)
    for item in coverage:
        item["percent"] = round((item["value"] / max_value) * 100) if max_value else 0

    return coverage
