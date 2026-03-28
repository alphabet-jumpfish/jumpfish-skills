from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from pathlib import Path


IGNORED_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    "dist",
    "build",
}


def scan_skill_trees(scan_roots: Iterable[Path]) -> dict:
    trees = []
    skills = []
    total_skills = 0

    for root in scan_roots:
        resolved_root = root.expanduser().resolve()
        if not resolved_root.exists() or not resolved_root.is_dir():
            continue

        root_skills: list[dict] = []
        tree = _build_tree_for_root(resolved_root, root_skills)
        trees.append(tree)
        skills.extend(root_skills)
        total_skills += tree["skill_count"]

    return {
        "total_roots": len(trees),
        "total_skills": total_skills,
        "skills": skills,
        "source_distribution": _build_source_distribution(skills),
        "roots": trees,
    }


def _build_tree_for_root(root: Path, skill_entries: list[dict]) -> dict:
    root_node = _new_dir_node(root.name or str(root), root)

    for current_root, dirnames, filenames in root.walk():
        dirnames[:] = sorted(name for name in dirnames if name not in IGNORED_DIRS)

        if "SKILL.md" not in filenames:
            continue

        skill_dir = current_root.resolve()
        relative_parts = skill_dir.relative_to(root).parts
        source = _infer_source(root, relative_parts)
        skill_entries.append(
            {
                "name": skill_dir.name,
                "path": str(skill_dir),
                "skill_file": str(skill_dir / "SKILL.md"),
                "source": source,
                "relative_path": "/".join(relative_parts),
                "scan_root": str(root),
            }
        )

        if not relative_parts:
            root_node.update(
                {
                    "type": "skill",
                    "skill_file": str(skill_dir / "SKILL.md"),
                    "source": source,
                }
            )
            continue

        _insert_skill(root_node, root, relative_parts, source)

    _finalize_node(root_node)
    return root_node


def _insert_skill(root_node: dict, scan_root: Path, relative_parts: tuple[str, ...], source: str) -> None:
    current = root_node
    current_path = scan_root

    for index, part in enumerate(relative_parts):
        current_path = current_path / part
        is_skill = index == len(relative_parts) - 1
        node_type = "skill" if is_skill else "directory"
        child = _get_or_create_child(current, part, current_path, node_type)

        if is_skill:
            child["skill_file"] = str(current_path / "SKILL.md")
            child["source"] = source

        current = child


def _get_or_create_child(parent: dict, name: str, path: Path, node_type: str) -> dict:
    for child in parent["children"]:
        if child["name"] == name and child["path"] == str(path):
            if node_type == "skill":
                child["type"] = "skill"
            return child

    child = _new_dir_node(name, path)
    child["type"] = node_type
    parent["children"].append(child)
    parent["children"].sort(key=lambda item: (item["type"] != "directory", item["name"]))
    return child


def _new_dir_node(name: str, path: Path) -> dict:
    return {
        "name": name,
        "path": str(path),
        "type": "directory",
        "skill_count": 0,
        "children_count": 0,
        "children": [],
    }


def _finalize_node(node: dict) -> int:
    child_skill_count = sum(_finalize_node(child) for child in node["children"])
    own_skill_count = 1 if node["type"] == "skill" else 0
    node["children_count"] = len(node["children"])
    node["skill_count"] = own_skill_count + child_skill_count
    return node["skill_count"]


def _build_source_distribution(skills: list[dict]) -> list[dict]:
    counts = Counter(skill["source"] for skill in skills)
    max_count = max(counts.values(), default=0)

    distribution = []
    for name, value in counts.most_common():
        percent = round((value / max_count) * 100) if max_count else 0
        distribution.append(
            {
                "name": name,
                "value": value,
                "percent": percent,
            }
        )
    return distribution


def _infer_source(scan_root: Path, relative_parts: tuple[str, ...]) -> str:
    if relative_parts:
        first_part = relative_parts[0]
        source_aliases = {
            ".system": "codex-system",
            ".user": "codex-user",
            ".builtin": "copilot-builtin",
        }
        return source_aliases.get(first_part, first_part.lstrip(".") or scan_root.name)

    return scan_root.name
