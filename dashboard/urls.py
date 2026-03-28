from django.urls import path

from .views import (
    dashboard_view,
    git_sync_view,
    prompts_view,
    rescan_view,
    search_install_view,
    skills_view,
)


urlpatterns = [
    path("", dashboard_view, name="dashboard"),
    path("skills/", skills_view, name="skills"),
    path("search-install/", search_install_view, name="search-install"),
    path("prompts/", prompts_view, name="prompts"),
    path("actions/rescan/", rescan_view, name="dashboard-rescan"),
    path("actions/git-sync/", git_sync_view, name="dashboard-git-sync"),
]
