from __future__ import annotations

from rest_framework import serializers
from rest_framework.request import Request

from config.utils import resolve_file_url
from .models import Project, Tag


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ["id", "name"]


class ProjectSerializer(serializers.ModelSerializer):
    thumbnail_url = serializers.SerializerMethodField()
    tags = TagSerializer(many=True, read_only=True)

    class Meta:
        model = Project
        fields = (
            "id",
            "title",
            "description",
            "repo",
            "deployed_url",
            "thumbnail_url",
            "image_width",
            "image_height",
            "emoji",
            "order",
            "switcher_order",
            "is_visible",
            "is_visible_switcher",
            "tags",
        )

    def get_thumbnail_url(self, obj: Project) -> str | None:
        request: Request | None = self.context.get("request")
        return resolve_file_url(obj.thumbnail, request)
