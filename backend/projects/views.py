from __future__ import annotations

from typing import Any, Optional

from django.db.models import Q, QuerySet
from django.utils.decorators import method_decorator
from django.http import HttpResponseRedirect, Http404, HttpRequest
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.request import Request
from rest_framework.response import Response

from config.cache import versioned_cache_page
from config.constants import CACHE_NAMESPACE_PROJECTS, MAX_QUERY_LIMIT
from config.utils import get_object_by_pk_or_slug
from .models import Project
from .serializers import ProjectSerializer


@method_decorator(versioned_cache_page(CACHE_NAMESPACE_PROJECTS), name="dispatch")
class ProjectViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ProjectSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self) -> QuerySet[Project]:
        queryset: QuerySet[Project] = Project.objects.prefetch_related("tags").order_by(
            "order"
        )

        is_visible: Optional[str] = self.request.query_params.get("is_visible")
        switcher: Optional[str] = self.request.query_params.get("switcher")
        get_all: Optional[str] = self.request.query_params.get("all")

        if is_visible == "true":
            queryset = queryset.filter(is_visible=True)
        elif switcher == "true":
            queryset = queryset.filter(is_visible_switcher=True).order_by(
                "switcher_order", "order"
            )
        elif get_all == "true":
            queryset = queryset.filter(Q(is_visible=True) | Q(is_visible_switcher=True))
        else:
            queryset = queryset.filter(is_visible_switcher=True).order_by(
                "switcher_order", "order"
            )

        return queryset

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

    def get_object(self) -> Project:
        queryset: QuerySet[Project] = self.get_queryset()
        lookup_url_kwarg: str = self.lookup_url_kwarg or self.lookup_field
        lookup: Any = self.kwargs.get(lookup_url_kwarg)

        obj = get_object_by_pk_or_slug(queryset, lookup)
        self.check_object_permissions(self.request, obj)
        return obj

    @action(detail=True, methods=["get"], url_path="og-image")
    def og_image(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseRedirect:
        """
        Returns an HTTP 302 Redirect to the actual project thumbnail image URL.
        Useful for dynamic og:image meta tags in decoupled frontend apps.
        """
        project: Project = self.get_object()
        if not project.thumbnail:
            raise Http404("This project has no thumbnail image.")
        
        # Build absolute URL in case it's a relative media URL (like in local development)
        image_url = request.build_absolute_uri(project.thumbnail.url)
        return HttpResponseRedirect(image_url)
