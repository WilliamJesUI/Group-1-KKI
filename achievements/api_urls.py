from django.urls import path

from achievements import api_views

# Different from the existing app_name = "achievements" so the names don't clash.
# Also unique in case teammates' API apps already use app_name = "api".
app_name = "achievements_api"

urlpatterns = [
    path("goals/", api_views.goal_list, name="goal-list"),
    path("goals/<int:goal_id>/", api_views.goal_detail, name="goal-detail"),
    path("goals/<int:goal_id>/log/", api_views.goal_log, name="goal-log"),
    path("milestones/", api_views.milestone_list, name="milestone-list"),
    path("milestones/<slug:slug>/claim/", api_views.milestone_claim, name="milestone-claim"),
]