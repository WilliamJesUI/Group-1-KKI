from rest_framework import serializers
from garden.models import Comment, Post
from plants.models import Plant
from events.models import Event


def absolute_url(request, value):
    if not value:
        return ""
    return request.build_absolute_uri(value) if request else value


class GardenPostSerializer(serializers.ModelSerializer):
    author_name = serializers.SerializerMethodField()
    username = serializers.CharField(source="author.username", read_only=True)
    age = serializers.CharField(source="age_label", read_only=True)
    plant_name = serializers.SerializerMethodField()
    plant_slug = serializers.SerializerMethodField()
    photo_url = serializers.SerializerMethodField()
    like_count = serializers.IntegerField(read_only=True)
    comment_count = serializers.IntegerField(read_only=True)
    is_liked = serializers.SerializerMethodField()
    can_edit = serializers.SerializerMethodField()
    can_delete = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = ["id", "author_name", "username", "age", "caption",
                  "plant_name", "plant_slug", "photo_url", "like_count",
                  "comment_count", "is_liked", "can_edit", "can_delete",
                  "created_at"]

    def get_author_name(self, obj):
        return obj.author.get_full_name() or obj.author.username

    def get_plant_name(self, obj):
        return obj.plant.name if obj.plant else ""

    def get_plant_slug(self, obj):
        return obj.plant.slug if obj.plant else ""

    def get_photo_url(self, obj):
        return absolute_url(self.context.get("request"), obj.photo_src)

    def get_is_liked(self, obj):
        return bool(getattr(obj, "is_liked", False))

    def get_can_edit(self, obj):
        user = self.context["request"].user
        return user.is_authenticated and obj.author_id == user.pk

    def get_can_delete(self, obj):
        from growyourgarden.permissions import can_delete
        return can_delete(self.context["request"].user, obj.author)


class GardenCommentSerializer(serializers.ModelSerializer):
    author_name = serializers.SerializerMethodField()
    age = serializers.CharField(source="age_label", read_only=True)
    can_delete = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ["id", "author_name", "text", "age", "can_delete", "created_at"]

    def get_author_name(self, obj):
        return obj.author.get_full_name() or obj.author.username

    def get_can_delete(self, obj):
        from growyourgarden.permissions import can_delete
        return can_delete(self.context["request"].user, obj.author)


class GardenPlantSerializer(serializers.ModelSerializer):
    photo_url = serializers.SerializerMethodField()

    class Meta:
        model = Plant
        fields = ["id", "name", "scientific_name", "category", "difficulty",
                  "description", "photo_url", "slug"]

    def get_photo_url(self, obj):
        return absolute_url(self.context.get("request"), obj.card_image_url)


class GardenEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = Event
        fields = ["id", "name", "start_time", "location"]
