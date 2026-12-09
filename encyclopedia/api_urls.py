from django.urls import path

from . import api_views

app_name = "api"

urlpatterns = [
    path("auth/logout/", api_views.api_logout, name="api-logout"),
    path("plants/", api_views.plant_list, name="plant-list"),
    path("plants/<slug:slug>/", api_views.plant_detail, name="plant-detail"),
    path("collections/", api_views.collection_list, name="collection-list"),
    path("collections/<int:collection_id>/", api_views.collection_detail, name="collection-detail"),
    path(
        "collections/<int:collection_id>/plants/<slug:slug>/",
        api_views.collection_plant,
        name="collection-plant",
    ),
]
