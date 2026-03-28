from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from api.git_scanner import scan_git_status, sync_git_repo
from api.local_git_scanner import is_allowed_git_repo, scan_git_projects
from api.prompt_scanner import scan_prompt_files
from api.skill_install import install_curated_skill
from api.scanner import scan_skill_trees
from api.tool_scanner import scan_available_tools, scan_tool_coverage


NAV_ITEMS = [
    {"key": "dashboard", "label": "总览", "url_name": "dashboard"},
    {"key": "skills", "label": "Skills", "url_name": "skills"},
    {"key": "local-git-management", "label": "本机Git管理", "url_name": "local-git-management"},
    {"key": "search-install", "label": "搜索安装", "url_name": "search-install"},
    {"key": "prompts", "label": "提示词", "url_name": "prompts"},
]


def dashboard_view(request):
    snapshot = build_dashboard_snapshot()
    context = {
        **build_base_context("dashboard", "总览", "OPERATOR VIEW"),
        **snapshot,
    }
    return render(request, "dashboard/home.html", context)


def skills_view(request):
    snapshot = build_dashboard_snapshot()
    query = request.GET.get("q", "").strip()
    skills = build_skill_catalog(snapshot["scan_result"]["skills"])
    filtered_skills = filter_records(skills, query, ["name", "description", "source", "relative_path"])

    context = {
        **build_base_context("skills", "Skills", "INSTALLED SKILLS"),
        **snapshot,
        "query": query,
        "skills": filtered_skills,
        "results_count": len(filtered_skills),
        "section_title": "已安装技能",
        "section_description": "这里展示当前机器扫描到的技能清单，支持按名称、描述、来源和路径筛选。",
    }
    return render(request, "dashboard/skills.html", context)


def search_install_view(request):
    snapshot = build_dashboard_snapshot()
    query = request.GET.get("q", "").strip()
    curated_scan = scan_skill_trees(settings.CURATED_SKILL_SCAN_ROOTS)
    installed_names = {skill["name"] for skill in snapshot["scan_result"]["skills"]}
    curated_skills = build_skill_catalog(curated_scan["skills"], installed_names=installed_names)
    filtered_skills = filter_records(curated_skills, query, ["name", "description", "source", "relative_path"])

    context = {
        **build_base_context("search-install", "搜索安装", "CURATED SEARCH"),
        **snapshot,
        "query": query,
        "skills": filtered_skills,
        "results_count": len(filtered_skills),
        "section_title": "可安装技能",
        "section_description": "这里展示 vendor imports 中可搜索的 curated skills，可先筛选再决定后续安装动作。",
    }
    return render(request, "dashboard/search_install.html", context)


def local_git_management_view(request):
    snapshot = build_dashboard_snapshot()
    query = request.GET.get("q", "").strip()
    projects = build_local_git_catalog(snapshot["local_git_summary"]["projects"])
    filtered_projects = filter_records(
        projects,
        query,
        ["name", "path", "branch", "upstream", "status_text"],
    )

    context = {
        **build_base_context("local-git-management", "本机Git管理", "LOCAL GIT PROJECTS"),
        **snapshot,
        "query": query,
        "projects": filtered_projects,
        "results_count": len(filtered_projects),
        "section_title": "本机 Git 工程",
        "section_description": "按工程目录展示当前机器纳管的 Git 项目，每个仓库都可以独立查看状态和执行同步。",
    }
    return render(request, "dashboard/local_git.html", context)


def prompts_view(request):
    snapshot = build_dashboard_snapshot()
    query = request.GET.get("q", "").strip()
    prompt_files = build_prompt_catalog(snapshot["prompt_summary"]["files"])
    filtered_files = filter_records(prompt_files, query, ["name", "relative_path", "root"])

    context = {
        **build_base_context("prompts", "提示词", "PROMPT FILES"),
        **snapshot,
        "query": query,
        "prompt_files": filtered_files,
        "results_count": len(filtered_files),
        "section_title": "提示词文件",
        "section_description": "这里展示已扫描到的提示词文件，支持按文件名、相对路径和根目录检索。",
    }
    return render(request, "dashboard/prompts.html", context)


@require_POST
def rescan_view(request):
    context = build_dashboard_snapshot()
    message = (
        f"重新扫描完成：{context['total_skills']} 个技能，"
        f"{context['prompt_summary']['total_files']} 个提示词文件。"
    )

    if _wants_json(request):
        return JsonResponse(
            {
                "success": True,
                "action": "rescan",
                "message": message,
                "snapshot": {
                    "generated_at": context["generated_at"],
                    "total_skills": context["total_skills"],
                    "prompt_files": context["prompt_summary"]["total_files"],
                    "git_changes": context["git_status"]["total_changes"],
                },
            },
            json_dumps_params={"ensure_ascii": False, "indent": 2},
        )

    messages.success(request, message)
    return redirect(request.POST.get("next") or "dashboard")


@require_POST
def install_skill_view(request):
    skill_relative_path = request.POST.get("skill_relative_path", "").strip()
    result = install_curated_skill(
        skill_relative_path=skill_relative_path,
        curated_roots=[Path(root) for root in settings.CURATED_SKILL_SCAN_ROOTS],
        install_root=Path(settings.SKILL_INSTALL_ROOT),
    )
    level = messages.SUCCESS if result["success"] else messages.WARNING

    if _wants_json(request):
        return JsonResponse(
            result,
            status=200 if result["success"] else 409,
            json_dumps_params={"ensure_ascii": False, "indent": 2},
        )

    messages.add_message(request, level, result["message"])
    next_url = request.POST.get("next") or reverse("search-install")
    return redirect(next_url)


@require_POST
def local_git_sync_view(request):
    repo_root = request.POST.get("repo_root", "").strip()
    repo_path = Path(repo_root)

    if not is_allowed_git_repo(repo_path, [Path(root) for root in settings.LOCAL_GIT_SCAN_ROOTS]):
        result = {
            "success": False,
            "action": "local-git-sync",
            "message": "该仓库不在允许的本机 Git 管理范围内。",
        }
    else:
        result = sync_git_repo(repo_path)
        result["action"] = "local-git-sync"

    level = messages.SUCCESS if result["success"] else messages.WARNING

    if _wants_json(request):
        return JsonResponse(
            result,
            status=200 if result["success"] else 409,
            json_dumps_params={"ensure_ascii": False, "indent": 2},
        )

    messages.add_message(request, level, result["message"])
    return redirect(request.POST.get("next") or reverse("local-git-management"))


@require_POST
def git_sync_view(request):
    result = sync_git_repo(Path(settings.GIT_REPO_ROOT))
    level = messages.SUCCESS if result["success"] else messages.WARNING

    if _wants_json(request):
        return JsonResponse(
            result,
            status=200 if result["success"] else 409,
            json_dumps_params={"ensure_ascii": False, "indent": 2},
        )

    messages.add_message(request, level, result["message"])
    return redirect(request.POST.get("next") or "dashboard")


def build_dashboard_snapshot() -> dict:
    scan_result = scan_skill_trees(settings.SKILL_SCAN_ROOTS)
    prompt_summary = scan_prompt_files([Path(root) for root in settings.PROMPT_SCAN_ROOTS])
    git_status = scan_git_status(Path(settings.GIT_REPO_ROOT))
    local_git_summary = scan_git_projects(
        [Path(root) for root in settings.LOCAL_GIT_SCAN_ROOTS],
        max_depth=settings.LOCAL_GIT_SCAN_MAX_DEPTH,
    )
    available_tools = scan_available_tools(settings.TOOL_CANDIDATES)
    tool_coverage = scan_tool_coverage(settings.TOOL_SKILL_ROOTS)
    total_skills = scan_result["total_skills"]

    summary_cards = [
        {"label": "总技能数", "value": total_skills},
        {"label": "Git 项目", "value": local_git_summary["total_projects"]},
        {"label": "来源类别", "value": len(scan_result["source_distribution"])},
        {"label": "提示词文件", "value": prompt_summary["total_files"]},
    ]

    quick_pulse = [
        {"label": "Skills", "value": total_skills},
        {"label": "Prompts", "value": prompt_summary["total_files"]},
        {"label": "Dirty 项目", "value": local_git_summary["dirty_projects"]},
    ]

    return {
        "scan_result": scan_result,
        "summary_cards": summary_cards,
        "quick_pulse": quick_pulse,
        "source_distribution": scan_result["source_distribution"],
        "tool_coverage": tool_coverage,
        "tools": available_tools,
        "git_status": git_status,
        "local_git_summary": local_git_summary,
        "prompt_summary": prompt_summary,
        "total_skills": total_skills,
        "generated_at": timezone.now().isoformat(),
    }


def build_base_context(active_nav: str, page_title: str, page_eyebrow: str) -> dict:
    nav_items = [
        {
            "key": item["key"],
            "label": item["label"],
            "href": reverse(item["url_name"]),
            "active": item["key"] == active_nav,
        }
        for item in NAV_ITEMS
    ]
    return {
        "nav_items": nav_items,
        "active_nav": active_nav,
        "page_title": page_title,
        "page_eyebrow": page_eyebrow,
    }


def build_skill_catalog(skills: list[dict], installed_names: set[str] | None = None) -> list[dict]:
    catalog = []
    installed_names = installed_names or set()

    for skill in skills:
        metadata = read_skill_metadata(Path(skill["skill_file"]))
        catalog.append(
            {
                "name": metadata["name"] or skill["name"],
                "description": metadata["description"] or "暂无描述",
                "source": skill["source"],
                "relative_path": skill["relative_path"],
                "path": skill["path"],
                "skill_file": skill["skill_file"],
                "install_path": skill["relative_path"],
                "installed": skill["name"] in installed_names,
            }
        )

    catalog.sort(key=lambda item: item["name"])
    return catalog


def build_prompt_catalog(prompt_files: list[dict]) -> list[dict]:
    catalog = []
    for prompt_file in prompt_files:
        catalog.append(
            {
                "name": prompt_file["name"],
                "relative_path": prompt_file["relative_path"],
                "root": prompt_file["root"],
                "path": prompt_file["path"],
            }
        )
    catalog.sort(key=lambda item: item["relative_path"])
    return catalog


def build_local_git_catalog(projects: list[dict]) -> list[dict]:
    catalog = []
    for project in projects:
        status = project["status"]
        catalog.append(
            {
                "name": project["name"],
                "path": project["path"],
                "branch": status["branch"] or "detached",
                "upstream": status["upstream"] or "-",
                "status": status["status"],
                "status_text": status["message"],
                "total_changes": status["total_changes"],
                "ahead": status["ahead"],
                "behind": status["behind"],
            }
        )
    return catalog


def read_skill_metadata(skill_file: Path) -> dict:
    metadata = {"name": None, "description": None}

    try:
        lines = skill_file.read_text(encoding="utf-8").splitlines()
    except OSError:
        return metadata

    if not lines or lines[0].strip() != "---":
        return metadata

    for line in lines[1:]:
        stripped = line.strip()
        if stripped == "---":
            break
        if ":" not in stripped:
            continue
        key, raw_value = stripped.split(":", 1)
        value = raw_value.strip().strip('"').strip("'")
        if key in metadata:
            metadata[key] = value

    return metadata


def filter_records(records: list[dict], query: str, fields: list[str]) -> list[dict]:
    if not query:
        return records

    keyword = query.casefold()
    filtered = []
    for record in records:
        haystack = " ".join(str(record.get(field, "")) for field in fields).casefold()
        if keyword in haystack:
            filtered.append(record)
    return filtered


def _wants_json(request) -> bool:
    accept_header = request.headers.get("Accept", "")
    requested_with = request.headers.get("X-Requested-With", "")
    return "application/json" in accept_header or requested_with == "XMLHttpRequest"
