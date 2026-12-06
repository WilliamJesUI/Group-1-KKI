from django.utils.html import strip_tags
from rest_framework import serializers

from plants.models import Plant
from .models import PlantCollection


class PlantSerializer(serializers.ModelSerializer):
    """Read-only representation of a plant in the encyclopedia API."""

    card_image_url = serializers.CharField(read_only=True)
    thumb_image_url = serializers.CharField(read_only=True)
    category_label = serializers.CharField(read_only=True)
    difficulty_badge_class = serializers.CharField(read_only=True)

    class Meta:
        model = Plant
        fields = [
            "id", "name", "slug", "scientific_name", "family",
            "category", "category_label", "difficulty",
            "difficulty_badge_class", "sunlight", "watering",
            "watering_every", "cycle", "care_estimated",
            "description", "description_url", "image_url",
            "card_image_url", "thumb_image_url", "image_credit",
            "image_credit_url", "trefle_id", "info_source",
        ]
        read_only_fields = fields


class PlantCollectionSerializer(serializers.ModelSerializer):
    """A user's collection, including a read-only representation of its plants."""

    # A collection name must be supplied for creation and full replacement (PUT).
    # PATCH remains partial because DRF ignores required fields in partial updates.
    name = serializers.CharField(required=True, max_length=100)
    plants = PlantSerializer(many=True, read_only=True)
    plant_ids = serializers.PrimaryKeyRelatedField(
        source="plants",
        many=True,
        queryset=Plant.objects.all(),
        write_only=True,
        required=False,
    )

    class Meta:
        model = PlantCollection
        fields = ["id", "name", "plants", "plant_ids", "updated_at"]
        read_only_fields = ["id", "plants", "updated_at"]

    def validate_name(self, value):
        value = strip_tags(value).strip()
        if not value:
            raise serializers.ValidationError("Collection name cannot be empty.")
        if len(value) > 100:
            raise serializers.ValidationError("Collection name cannot exceed 100 characters.")
        return value
