from __future__ import annotations

import shutil
from pathlib import Path


def install_curated_skill(
    skill_relative_path: str,
    curated_roots: list[Path],
    install_root: Path,
) -> dict:
    if not skill_relative_path:
        return {
            "success": False,
            "message": "缺少技能路径，无法安装。",
        }

    source_dir = find_curated_skill_source(skill_relative_path, curated_roots)
    if source_dir is None:
        return {
            "success": False,
            "message": "没有找到对应的 curated skill。",
        }

    skill_file = source_dir / "SKILL.md"
    if not skill_file.exists():
        return {
            "success": False,
            "message": "目标目录不是有效的 skill，缺少 SKILL.md。",
        }

    destination_root = install_root.expanduser().resolve()
    destination_dir = destination_root / source_dir.name

    if destination_dir.exists():
        return {
            "success": False,
            "message": f"技能 `{source_dir.name}` 已安装，已跳过覆盖。",
            "source_dir": str(source_dir),
            "destination_dir": str(destination_dir),
        }

    try:
        destination_root.mkdir(parents=True, exist_ok=True)
        shutil.copytree(source_dir, destination_dir)
    except OSError as exc:
        return {
            "success": False,
            "message": f"安装失败：{exc}",
            "source_dir": str(source_dir),
            "destination_dir": str(destination_dir),
        }

    return {
        "success": True,
        "message": f"技能 `{source_dir.name}` 安装完成。重启 Codex 后即可生效。",
        "source_dir": str(source_dir),
        "destination_dir": str(destination_dir),
    }


def find_curated_skill_source(skill_relative_path: str, curated_roots: list[Path]) -> Path | None:
    normalized_path = Path(skill_relative_path)

    for root in curated_roots:
        resolved_root = root.expanduser().resolve()
        source_dir = (resolved_root / normalized_path).resolve()
        if not _is_within_root(source_dir, resolved_root):
            continue
        if source_dir.is_dir():
            return source_dir

    return None


def _is_within_root(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False
