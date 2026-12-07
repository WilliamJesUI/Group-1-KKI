from django.urls import path
from garden import api_views, views

app_name = "garden"

urlpatterns = [
    path("", views.show_garden, name="show_garden"),
    path("posts/create/", views.create_post, name="create_post"),
    path("posts/<uuid:post_id>/photo/", views.show_post_photo, name="show_post_photo"),
    path("posts/<uuid:post_id>/edit/", views.edit_post, name="edit_post"),
    path("posts/<uuid:post_id>/delete/", views.delete_post, name="delete_post"),
    path("posts/<uuid:post_id>/like/", views.like_post, name="like_post"),
    path("posts/<uuid:post_id>/comments/", views.show_comments, name="show_comments"),
    path("posts/<uuid:post_id>/comments/add/", views.add_comment, name="add_comment"),
    path("comments/<int:comment_id>/delete/", views.delete_comment, name="delete_comment"),
    path("plant-of-the-week/", views.set_plant_of_the_week, name="set_plant_of_the_week"),
    path("api/posts/", api_views.garden_posts_api, name="api_posts"),
    path("api/posts/<uuid:post_id>/", api_views.garden_post_detail_api, name="api_post_detail"),
    path("api/posts/<uuid:post_id>/like/", api_views.garden_like_api, name="api_post_like"),
    path("api/posts/<uuid:post_id>/comments/", api_views.garden_comments_api, name="api_comments"),
    path("api/comments/<int:comment_id>/", api_views.garden_comment_delete_api, name="api_comment_delete"),
    path("api/plants/", api_views.garden_plants_api, name="api_plants"),
    path("api/overview/", api_views.garden_overview_api, name="api_overview"),
]
