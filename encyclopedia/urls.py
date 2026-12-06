from django.urls import include, path

from . import views

app_name = "encyclopedia"

urlpatterns = [
    path("api/v1/", include(("encyclopedia.api_urls", "api"), namespace="api")),
    path("api-auth/", include("rest_framework.urls")),
    path("", views.encyclopedia, name="index"),
    path("collection/", views.my_collection, name="collection"),
    path("collection/create/", views.create_collection, name="create_collection"),
    path("collection/<int:collection_id>/delete/", views.delete_collection, name="delete_collection",),
    path("collection/<slug:slug>/remove/", views.remove_from_collection, name="remove_from_collection",),
    path("<slug:slug>/save/", views.toggle_saved, name="toggle_saved"),
    path("<slug:slug>/", views.plant_detail, name="detail"),
]
