from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.decorators import (
    api_view, authentication_classes, permission_classes,
)
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from plants.models import Plant
from .models import PlantCollection
from .permissions import IsCollectionOwner
from .serializers import PlantCollectionSerializer, PlantSerializer


# Token authentication is used by the Flutter app; sessions remain available to the web API.
COLLECTION_AUTH = [TokenAuthentication, SessionAuthentication]


@api_view(["GET", "HEAD"])
@authentication_classes([SessionAuthentication])
@permission_classes([AllowAny])
def plant_list(request):
    """Return the public plant directory; optional filters mirror the HTML directory."""
    plants = Plant.objects.all().order_by("name", "id")
    query = request.query_params.get("q", "").strip()
    category = request.query_params.get("category", "").strip()
    difficulty = request.query_params.get("difficulty", "").strip()

    if query:
        from django.db.models import Q
        plants = plants.filter(
            Q(name__icontains=query)
            | Q(scientific_name__icontains=query)
            | Q(family__icontains=query)
        )
    if category and category != "all":
        plants = plants.filter(category=category)
    if difficulty:
        plants = plants.filter(difficulty=difficulty)

    serializer = PlantSerializer(plants, many=True, context={"request": request})
    return Response(serializer.data)


@api_view(["GET", "HEAD"])
@authentication_classes([SessionAuthentication])
@permission_classes([AllowAny])
def plant_detail(request, slug):
    plant = get_object_or_404(Plant, slug=slug)
    serializer = PlantSerializer(plant, context={"request": request})
    return Response(serializer.data)


@api_view(["GET", "HEAD", "POST"])
@authentication_classes(COLLECTION_AUTH)
@permission_classes([IsAuthenticated])
def collection_list(request):
    """List only the signed-in user's collections, or create a new one."""
    if request.method in ("GET", "HEAD"):
        collections = PlantCollection.objects.filter(
            user=request.user
        ).prefetch_related("plants")
        serializer = PlantCollectionSerializer(
            collections, many=True, context={"request": request}
        )
        return Response(serializer.data)

    serializer = PlantCollectionSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    collection = serializer.save(user=request.user)
    return Response(
        PlantCollectionSerializer(collection, context={"request": request}).data,
        status=status.HTTP_201_CREATED,
    )


@api_view(["GET", "HEAD", "PUT", "PATCH", "DELETE"])
@authentication_classes(COLLECTION_AUTH)
@permission_classes([IsAuthenticated])
def collection_detail(request, collection_id):
    """Retrieve, update, or delete a collection owned by the current user."""
    collection = get_object_or_404(
        PlantCollection.objects.prefetch_related("plants"), pk=collection_id
    )
    if not IsCollectionOwner().has_object_permission(request, None, collection):
        raise NotFound("Collection not found.")
    if request.method in ("GET", "HEAD"):
        serializer = PlantCollectionSerializer(
            collection, context={"request": request}
        )
        return Response(serializer.data)

    if request.method == "DELETE":
        collection.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    serializer = PlantCollectionSerializer(
        collection,
        data=request.data,
        partial=request.method == "PATCH",
    )
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(
        PlantCollectionSerializer(collection, context={"request": request}).data
    )


@api_view(["POST", "DELETE"])
@authentication_classes(COLLECTION_AUTH)
@permission_classes([IsAuthenticated])
def collection_plant(request, collection_id, slug):
    """Add a plant to a collection with POST, or remove it with DELETE."""
    collection = get_object_or_404(PlantCollection, pk=collection_id)
    if not IsCollectionOwner().has_object_permission(request, None, collection):
        raise NotFound("Collection not found.")
    plant = get_object_or_404(Plant, slug=slug)

    if request.method == "POST":
        collection.plants.add(plant)
        return Response(
            PlantCollectionSerializer(collection, context={"request": request}).data,
            status=status.HTTP_200_OK,
        )

    collection.plants.remove(plant)
    return Response(
        PlantCollectionSerializer(collection, context={"request": request}).data,
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def api_logout(request):
    """Revoke the token used by the mobile client."""
    if request.auth is not None:
        request.auth.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)
