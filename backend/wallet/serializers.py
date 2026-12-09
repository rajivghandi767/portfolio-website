from __future__ import annotations

from rest_framework import serializers
from rest_framework.request import Request

from config.utils import resolve_file_url
from .models import Card


class CardSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Card
        fields = [
            "id",
            "card_name",
            "description",
            "annual_fee",
            "referral_link",
            "image_url",
            "image_width",
            "image_height",
            "order",
        ]

    def get_image_url(self, obj: Card) -> str | None:
        request: Request | None = self.context.get("request")
        return resolve_file_url(obj.image, request)
