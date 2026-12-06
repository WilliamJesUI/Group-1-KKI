from django.utils.html import strip_tags
from rest_framework import serializers

from plants.models import Plant
from .models import PlantCollection


class PlantSerializer(serializers.ModelSerializer):
    """The public, read-only representation of a plant in the encyclopedia."""

    category_label = serializers.CharField(read_only=True)
    card_image_url = serializers.CharField(read_only=True)
    sunlight_label = serializers.CharField(source="get_sunlight_display", read_only=True)
    watering_label = serializers.CharField(source="get_watering_display", read_only=True)
    difficulty_label = serializers.CharField(source="get_difficulty_display", read_only=True)

    class Meta:
        model = Plant
        fields = [
            "id", "name", "slug", "scientific_name", "family", "category",
            "category_label", "difficulty", "difficulty_label", "sunlight",
            "sunlight_label", "watering", "watering_label", "watering_every",
            "cycle", "description", "description_url", "card_image_url",
            "care_estimated", "info_source",
        ]
        read_only_fields = fields


class PlantCollectionSerializer(serializers.ModelSerializer):
    """A user's collection; its plants are shown as safe nested plant summaries."""

    plants = PlantSerializer(many=True, read_only=True)
    plant_ids = serializers.PrimaryKeyRelatedField(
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
        return value

    def create(self, validated_data):
        plants = validated_data.pop("plant_ids", [])
        collection = PlantCollection.objects.create(**validated_data)
        if plants:
            collection.plants.set(plants)
            from .models import SavedPlant
            SavedPlant.objects.bulk_create(
                [SavedPlant(user=collection.user, plant=plant) for plant in plants],
                ignore_conflicts=True,
            )
        return collection

    def update(self, instance, validated_data):
        plants = validated_data.pop("plant_ids", None)
        instance = super().update(instance, validated_data)
        if plants is not None:
            instance.plants.set(plants)
            from .models import SavedPlant
            # Keep the bookmark table in step with this collection, while preserving
            # bookmarks for plants that remain in another collection.
            for plant in Plant.objects.filter(saved_by__user=instance.user).distinct():
                if not PlantCollection.objects.filter(user=instance.user, plants=plant).exists():
                    SavedPlant.objects.filter(user=instance.user, plant=plant).delete()
            SavedPlant.objects.bulk_create(
                [SavedPlant(user=instance.user, plant=plant) for plant in plants],
                ignore_conflicts=True,
            )
        return instance
