from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import (
    api_view, authentication_classes, permission_classes,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from plants.models import Plant
from .models import PlantCollection
from .serializers import PlantCollectionSerializer, PlantSerializer


@api_view(["GET", "HEAD"])
@authentication_classes([SessionAuthentication])
def plant_list(request):
    """GET /encyclopedia/api/v1/plants/ — public searchable plant directory."""
    plants = Plant.objects.all().order_by("name", "id")
    query = request.query_params.get("q", "").strip()
    category = request.query_params.get("category", "").strip().lower()
    difficulty = request.query_params.get("difficulty", "").strip().lower()

    if query:
        plants = plants.filter(
            Q(name__icontains=query)
            | Q(scientific_name__icontains=query)
            | Q(family__icontains=query)
        )
    if category in {"herbs", "vegetables", "flowers"}:
        plants = plants.filter(category=category)
    if difficulty in {"easy", "medium", "hard"}:
        plants = plants.filter(difficulty=difficulty)

    return Response(PlantSerializer(plants, many=True, context={"request": request}).data)


@api_view(["GET", "HEAD"])
@authentication_classes([SessionAuthentication])
def plant_detail(request, slug):
    """GET /encyclopedia/api/v1/plants/<slug>/ — one public plant."""
    plant = get_object_or_404(Plant, slug=slug)
    return Response(PlantSerializer(plant, context={"request": request}).data)


@api_view(["GET", "HEAD", "POST"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def collection_list(request):
    """List the signed-in user's collections or create a new one."""
    if request.method in ("GET", "HEAD"):
        collections = PlantCollection.objects.filter(user=request.user).prefetch_related("plants")
        return Response(PlantCollectionSerializer(collections, many=True).data)

    serializer = PlantCollectionSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    collection = serializer.save(user=request.user)
    return Response(PlantCollectionSerializer(collection).data, status=status.HTTP_201_CREATED)


@api_view(["GET", "HEAD", "PATCH", "PUT", "DELETE"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def collection_detail(request, collection_id):
    """Retrieve, rename/replace, or delete one collection owned by the caller."""
    collection = get_object_or_404(
        PlantCollection.objects.prefetch_related("plants"),
        pk=collection_id,
        user=request.user,
    )

    if request.method in ("GET", "HEAD"):
        return Response(PlantCollectionSerializer(collection).data)
    if request.method == "DELETE":
        # A SavedPlant bookmark should exist only while the plant is in at least one of this user's collections.
        plant_ids = list(collection.plants.values_list("id", flat=True))
        collection.delete()
        from .models import SavedPlant
        for plant_id in plant_ids:
            if not PlantCollection.objects.filter(user=request.user, plants__id=plant_id).exists():
                SavedPlant.objects.filter(user=request.user, plant_id=plant_id).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    serializer = PlantCollectionSerializer(
        collection,
        data=request.data,
        partial=request.method == "PATCH",
    )
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(PlantCollectionSerializer(serializer.instance).data)
