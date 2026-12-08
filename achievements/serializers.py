from django.utils.html import strip_tags
from rest_framework import serializers

from achievements.models import Goal, Milestone, ProgressLog


class GoalSerializer(serializers.ModelSerializer):
    # "plant" is written as an id; "plant_name" is only for showing.
    plant_name = serializers.StringRelatedField(source="plant", read_only=True)
    # done / percent / is_complete are @property on the model, so they can only be read.
    done = serializers.IntegerField(read_only=True)
    percent = serializers.IntegerField(read_only=True)
    is_complete = serializers.BooleanField(read_only=True)

    class Meta:
        model = Goal
        fields = [
            "id", "title", "plant", "plant_name", "target",
            "finish_by", "reason",
            "done", "percent", "is_complete", "created_at",
        ]
        # "user" is not listed, so the client can never choose the owner.
        read_only_fields = ["id", "created_at"]

    def validate_title(self, value):
        value = strip_tags(value).strip()
        if not value:
            raise serializers.ValidationError("Title cannot be empty.")
        return value

    def validate_reason(self, value):
        return strip_tags(value)


class ProgressLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProgressLog
        fields = ["id", "amount", "date", "note", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate_note(self, value):
        return strip_tags(value)

class MilestoneSerializer(serializers.ModelSerializer):
    # Read-only on purpose: milestones are created in /admin/, not through the API.
    plant = serializers.SlugRelatedField(read_only=True, slug_field="slug")

    class Meta:
        model = Milestone
        fields = [
            "slug", "title", "description", "metric", "target",
            "icon", "tone", "plant", "category",
        ]


class MilestoneCardSerializer(serializers.Serializer):
    # Serializes one entry of services.build_milestones(): a dict, not a model.
    milestone = MilestoneSerializer(read_only=True)
    percent = serializers.IntegerField(read_only=True)
    claimed = serializers.BooleanField(read_only=True)
    pending = serializers.BooleanField(read_only=True)
    ready = serializers.BooleanField(read_only=True)
    status = serializers.CharField(read_only=True, allow_null=True)
