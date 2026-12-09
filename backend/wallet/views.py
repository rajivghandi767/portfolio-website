from __future__ import annotations

from typing import Any

from django.conf import settings
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.request import Request
from rest_framework.response import Response

from config.constants import MAX_QUERY_LIMIT
from .models import Card
from .serializers import CardSerializer


@method_decorator(cache_page(settings.CACHE_TTL), name="dispatch")
class CardViewSet(viewsets.ReadOnlyModelViewSet):  # type: ignore[type-arg]
    """Read-only API endpoint for the cached credit card catalog."""

    queryset = Card.objects.all()
    serializer_class = CardSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def list(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        queryset = self.filter_queryset(self.get_queryset())
        limit_raw = request.query_params.get("limit")
        if limit_raw:
            try:
                limit = int(limit_raw)
                if limit > 0:
                    queryset = queryset[: min(limit, MAX_QUERY_LIMIT)]
            except ValueError:
                pass

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
