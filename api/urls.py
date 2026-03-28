from django.urls import path

from .views import skill_tree_view


urlpatterns = [
    path("skill-tree/", skill_tree_view, name="skill-tree"),
]
