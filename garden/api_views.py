from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.decorators import api_view, authentication_classes, parser_classes
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import permission_classes
from rest_framework.response import Response

from events.models import Event
from garden.api_serializers import (
    GardenPostSerializer, GardenCommentSerializer, GardenPlantSerializer,
    GardenEventSerializer,
)
from garden.forms import CommentForm, PostForm
from garden.models import Comment, Post
from garden.views import (
    GARDEN_FILTERS, filter_posts, get_plant_of_the_week,
    posts_for, save_post_from_form,
)
from growyourgarden.permissions import can_delete, is_moderator
from plants.models import Plant


def post_data(request, post):
    return GardenPostSerializer(
        posts_for(request.user).get(pk=post.pk),
        context={"request": request},
    ).data


@api_view(["GET", "POST"])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@parser_classes([JSONParser, FormParser, MultiPartParser])
def garden_posts_api(request):
    if request.method == "POST":
        if not request.user.is_authenticated:
            return Response({"detail": "Please log in first."}, status=401)
        form = PostForm(request.data, request.FILES)
        if not form.is_valid():
            return Response(form.errors, status=400)
        post = form.save(commit=False)
        post.author = request.user
        save_post_from_form(post, form)
        return Response(post_data(request, post), status=201)

    selected = request.query_params.get("filter", "all")
    if selected not in dict(GARDEN_FILTERS):
        selected = "all"
    posts = filter_posts(posts_for(request.user), selected, request.user)
    slug = request.query_params.get("plant", "").strip()
    if slug:
        posts = posts.filter(plant__slug=slug)
    return Response({
        "filter": selected,
        "posts": GardenPostSerializer(
            posts, many=True, context={"request": request}
        ).data,
    })


@api_view(["GET", "PATCH", "DELETE"])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@parser_classes([JSONParser, FormParser, MultiPartParser])
def garden_post_detail_api(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if request.method == "GET":
        return Response(post_data(request, post))
    if not request.user.is_authenticated:
        return Response({"detail": "Please log in first."}, status=401)
    if request.method == "DELETE":
        if not can_delete(request.user, post.author):
            return Response({"detail": "Not allowed."}, status=403)
        post.delete()
        return Response(status=204)
    if post.author_id != request.user.pk:
        return Response({"detail": "Only the author may edit."}, status=403)
    # The mobile client sends the complete edited caption and plant selection.
    form = PostForm(request.data, request.FILES, instance=post)
    if not form.is_valid():
        return Response(form.errors, status=400)
    save_post_from_form(form.save(commit=False), form)
    return Response(post_data(request, post))


@api_view(["POST"])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@permission_classes([IsAuthenticated])
def garden_like_api(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    liked = request.data.get("liked")
    if not isinstance(liked, bool):
        return Response({"detail": "liked must be true or false."}, status=400)
    if liked:
        post.likes.add(request.user)
    else:
        post.likes.remove(request.user)
    return Response({"liked": liked, "like_count": post.likes.count()})


@api_view(["GET", "POST"])
@authentication_classes([TokenAuthentication, SessionAuthentication])
def garden_comments_api(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if request.method == "GET":
        comments = post.comments.select_related("author__profile")
        return Response(GardenCommentSerializer(
            comments, many=True, context={"request": request}
        ).data)
    if not request.user.is_authenticated:
        return Response({"detail": "Please log in first."}, status=401)
    form = CommentForm(request.data)
    if not form.is_valid():
        return Response(form.errors, status=400)
    comment = form.save(commit=False)
    comment.post = post
    comment.author = request.user
    comment.save()
    return Response(GardenCommentSerializer(
        comment, context={"request": request}
    ).data, status=201)


@api_view(["DELETE"])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@permission_classes([IsAuthenticated])
def garden_comment_delete_api(request, comment_id):
    comment = get_object_or_404(Comment.objects.select_related("author"), pk=comment_id)
    if not can_delete(request.user, comment.author):
        return Response({"detail": "Not allowed."}, status=403)
    comment.delete()
    return Response(status=204)


@api_view(["GET"])
@authentication_classes([TokenAuthentication, SessionAuthentication])
def garden_plants_api(request):
    plants = Plant.objects.order_by("name")
    return Response(GardenPlantSerializer(
        plants, many=True, context={"request": request}
    ).data)


@api_view(["GET", "POST"])
@authentication_classes([TokenAuthentication, SessionAuthentication])
def garden_overview_api(request):
    if request.method == "POST":
        if not request.user.is_authenticated or not is_moderator(request.user):
            return Response({"detail": "Moderator permission required."}, status=403)
        from garden.forms import PlantOfTheWeekForm
        form = PlantOfTheWeekForm(request.data)
        if not form.is_valid():
            return Response(form.errors, status=400)
        form.save()

    plant, short_line = get_plant_of_the_week()
    events = Event.objects.filter(
        start_time__gte=timezone.now()
    ).order_by("start_time")[:3]
    plant_data = None
    if plant:
        plant_data = GardenPlantSerializer(plant, context={"request": request}).data
        plant_data["short_line"] = short_line or plant.description[:160]
    return Response({
        "plant_of_the_week": plant_data,
        "can_moderate": bool(request.user.is_authenticated and is_moderator(request.user)),
        "upcoming_events": GardenEventSerializer(events, many=True).data,
        "garden_tip": "Water the soil, not the leaves. Early morning is best.",
    })
