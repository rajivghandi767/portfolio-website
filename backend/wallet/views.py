from __future__ import annotations

from typing import Any

from django.utils.decorators import method_decorator
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.request import Request
from rest_framework.response import Response

from config.cache import versioned_cache_page
from config.constants import CACHE_NAMESPACE_WALLET, MAX_QUERY_LIMIT
from .models import Card
from .serializers import CardSerializer


@method_decorator(versioned_cache_page(CACHE_NAMESPACE_WALLET), name="dispatch")
class CardViewSet(viewsets.ReadOnlyModelViewSet):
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
