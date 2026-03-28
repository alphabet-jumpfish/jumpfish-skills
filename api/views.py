from __future__ import annotations

from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.http import JsonResponse

from .git_scanner import scan_git_status
from .prompt_scanner import scan_prompt_files
from .scanner import scan_skill_trees
from .tool_scanner import scan_available_tools, scan_tool_coverage


def skill_tree_view(request):
    requested_root = request.GET.get("root")

    if requested_root:
        scan_roots = [Path(requested_root)]
    else:
        scan_roots = [Path(root) for root in settings.SKILL_SCAN_ROOTS]

    payload = scan_skill_trees(scan_roots)
    payload["prompt_summary"] = scan_prompt_files(
        [Path(root) for root in settings.PROMPT_SCAN_ROOTS]
    )
    payload["git_status"] = scan_git_status(Path(settings.GIT_REPO_ROOT))
    payload["available_tools"] = scan_available_tools(settings.TOOL_CANDIDATES)
    payload["tool_coverage"] = scan_tool_coverage(settings.TOOL_SKILL_ROOTS)
    payload["requested_root"] = requested_root
    payload["scanned_at"] = datetime.now().astimezone().isoformat()
    return JsonResponse(payload, json_dumps_params={"ensure_ascii": False, "indent": 2})
