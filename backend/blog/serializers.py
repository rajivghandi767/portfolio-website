from __future__ import annotations

from rest_framework import serializers
from rest_framework.request import Request

from config.utils import resolve_file_url
from .models import Category, Post


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name"]


class PostSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    tags = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = [
            "id",
            "title",
            "body",
            "created_on",
            "last_modified",
            "image_url",
            "image_width",
            "image_height",
            "categories",
            "tags",
            "order",
            "status",
            "publish_date",
            "slug",
        ]

    def get_image_url(self, obj: Post) -> str | None:
        request: Request | None = self.context.get("request")
        return resolve_file_url(obj.image, request)

    def get_tags(self, obj: Post) -> list[str]:
        return [cat.name for cat in obj.categories.all()]
