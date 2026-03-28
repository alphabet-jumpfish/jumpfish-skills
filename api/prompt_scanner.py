from __future__ import annotations

from pathlib import Path


IGNORED_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "__pycache__",
    "node_modules",
    "dist",
    "build",
}

IGNORED_FILES = {
    ".DS_Store",
}


def scan_prompt_files(prompt_roots: list[Path]) -> dict:
    files = []
    roots = []

    for root in prompt_roots:
        resolved_root = root.expanduser().resolve()
        if not resolved_root.exists() or not resolved_root.is_dir():
            continue

        root_files = []
        for current_root, dirnames, filenames in resolved_root.walk():
            dirnames[:] = sorted(name for name in dirnames if name not in IGNORED_DIRS)

            for filename in sorted(filenames):
                if filename in IGNORED_FILES:
                    continue

                file_path = current_root / filename
                prompt_file = {
                    "name": filename,
                    "path": str(file_path),
                    "root": str(resolved_root),
                    "relative_path": str(file_path.relative_to(resolved_root)),
                }
                root_files.append(prompt_file)
                files.append(prompt_file)

        roots.append(
            {
                "path": str(resolved_root),
                "file_count": len(root_files),
            }
        )

    return {
        "total_roots": len(roots),
        "total_files": len(files),
        "roots": roots,
        "files": files,
    }
