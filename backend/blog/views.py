from __future__ import annotations

import html
import re
from typing import Any

from django.db.models import QuerySet
from django.http import HttpRequest, HttpResponse
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.conf import settings
from rest_framework import mixins, viewsets
from rest_framework.permissions import IsAuthenticatedOrReadOnly, AllowAny
from rest_framework.exceptions import PermissionDenied
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.filters import SearchFilter
import django_filters
from django_filters.rest_framework import DjangoFilterBackend
from django.core.signing import TimestampSigner, BadSignature, SignatureExpired

from config.cache import versioned_cache_page
from config.constants import (
    CACHE_NAMESPACE_BLOG,
    MAX_QUERY_LIMIT,
    OG_IMAGE_HEIGHT,
    OG_IMAGE_WIDTH,
    PREVIEW_TOKEN_MAX_AGE,
    SEO_DESCRIPTION_MAX_LENGTH,
)
from config.utils import get_object_by_pk_or_slug
from .models import Category, Post
from .serializers import CategorySerializer, PostSerializer
from info.models import Info


class PostPreviewViewSet(mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """
    Serves individual blog posts and drafts for previewing by staff admins or via signed preview token.
    Listing is intentionally disabled and responses are not cached.
    """

    queryset = Post.objects.prefetch_related("categories").all()
    serializer_class = PostSerializer
    permission_classes = [AllowAny]

    def get_object(self) -> Post:
        queryset: QuerySet[Post] = self.get_queryset()
        lookup_url_kwarg: str = self.lookup_url_kwarg or self.lookup_field
        lookup: Any = self.kwargs.get(lookup_url_kwarg)

        token = self.request.query_params.get("token")
        unsigned_identifier: str | None = None
        if not token:
            if not (self.request.user.is_authenticated and self.request.user.is_staff):
                raise PermissionDenied(
                    "Staff authentication or secure preview token required."
                )
        else:
            try:
                signer = TimestampSigner()
                unsigned_identifier = signer.unsign(
                    str(token), max_age=PREVIEW_TOKEN_MAX_AGE
                )
            except (BadSignature, SignatureExpired):
                raise PermissionDenied("Invalid or expired preview token.")

        obj = get_object_by_pk_or_slug(queryset, lookup)
        if unsigned_identifier is not None:
            valid_identifiers = {str(obj.pk)}
            if obj.slug:
                valid_identifiers.add(obj.slug)
            if unsigned_identifier not in valid_identifiers:
                raise PermissionDenied("Invalid or expired preview token.")

        self.check_object_permissions(self.request, obj)
        return obj


@method_decorator(versioned_cache_page(CACHE_NAMESPACE_BLOG), name="dispatch")
class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Serves blog category definitions.

    Wrapped with cache_page to intercept the Django dispatch cycle and serve responses
    directly from Redis, drastically reducing DB load for public read-only traffic.
    """

    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]


class PostFilter(django_filters.FilterSet):
    tag = django_filters.CharFilter(field_name="categories__name", lookup_expr="exact")
    categories__name = django_filters.CharFilter(
        field_name="categories__name", lookup_expr="exact"
    )

    class Meta:
        model = Post
        fields = ["tag", "categories__name"]


@method_decorator(versioned_cache_page(CACHE_NAMESPACE_BLOG), name="dispatch")
class PostViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Serves blog posts and their metadata.

    Wrapped with cache_page to serve serialized post data directly from memory.
    """

    queryset = Post.objects.all()
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, SearchFilter]
    filterset_class = PostFilter
    search_fields = ["title", "body", "categories__name"]

    def get_queryset(self) -> QuerySet[Post]:
        return (
            Post.objects.filter(
                status=Post.StatusChoices.PUBLISHED, publish_date__lte=timezone.now()
            )
            .prefetch_related("categories")
            .distinct()
        )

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

    @action(detail=False)
    def tags(self, request: HttpRequest) -> Response:
        tags_list = self.get_queryset().exclude(categories__isnull=True).values_list('categories__name', flat=True).distinct()
        return Response(sorted([t for t in tags_list if t]))

    def get_object(self) -> Post:
        queryset: QuerySet[Post] = self.get_queryset()
        lookup_url_kwarg: str = self.lookup_url_kwarg or self.lookup_field
        lookup: Any = self.kwargs.get(lookup_url_kwarg)

        obj = get_object_by_pk_or_slug(queryset, lookup)
        self.check_object_permissions(self.request, obj)
        return obj


@versioned_cache_page(CACHE_NAMESPACE_BLOG)
def seo_blog_post(request: HttpRequest, slug: str) -> HttpResponse:
    published_posts = Post.objects.filter(
        status=Post.StatusChoices.PUBLISHED, publish_date__lte=timezone.now()
    ).prefetch_related("categories")
    post = get_object_by_pk_or_slug(published_posts, slug)

    # Image URL: GCS returns an absolute URL; build_absolute_uri is a no-op for absolute URLs
    image_url = ""
    if post.image:
        image_url = request.build_absolute_uri(post.image.url)

    # Canonical URL — always resolves to the public frontend domain, never the API subdomain
    post_slug: str = post.slug or str(post.pk)
    canonical_url = f"{settings.SITE_URL}/blog/{post_slug}/"

    # Strip HTML tags from CKEditor body (stored as HTML) to produce a plain-text excerpt
    plain_body = re.sub(r"<[^>]+>", "", post.body)
    plain_body = re.sub(r"\s+", " ", plain_body).strip()
    description: str = (
        plain_body[:SEO_DESCRIPTION_MAX_LENGTH] if plain_body else post.title
    )

    # article:author — Post model has no author field; pull name from Info.site_header
    info = Info.objects.first()
    author_name: str = info.site_header if info else "Rajiv Wallace"

    # Escape all dynamic content before embedding in HTML attributes
    safe_title = html.escape(post.title)
    safe_description = html.escape(description)
    safe_image_url = html.escape(image_url)
    safe_canonical_url = html.escape(canonical_url)
    safe_author = html.escape(author_name)

    # Build optional article timestamp / category tags from actual model fields:
    # post.publish_date, post.last_modified, post.categories (M2M -> Category.name)
    optional_tags: list[str] = []
    if post.publish_date:
        optional_tags.append(
            f'    <meta property="article:published_time" content="{html.escape(post.publish_date.isoformat())}" />'
        )
    if post.last_modified:
        optional_tags.append(
            f'    <meta property="article:modified_time"  content="{html.escape(post.last_modified.isoformat())}" />'
        )
    for category in post.categories.all():
        optional_tags.append(
            f'    <meta property="article:section" content="{html.escape(category.name)}" />'
        )
    optional_tags_html = "\n".join(optional_tags)

    response_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>{safe_title}</title>
    <meta name="description" content="{safe_description}" />

    <!-- Open Graph -->
    <meta property="og:type" content="article" />
    <meta property="og:url" content="{safe_canonical_url}" />
    <meta property="og:site_name" content="{safe_author}" />
    <meta property="og:locale" content="en_US" />
    <meta property="og:title" content="{safe_title}" />
    <meta property="og:description" content="{safe_description}" />
    <meta property="og:image" content="{safe_image_url}" />
    <meta property="og:image:alt" content="{safe_title}" />
    <meta property="og:image:width" content="{OG_IMAGE_WIDTH}" />
    <meta property="og:image:height" content="{OG_IMAGE_HEIGHT}" />

    <!-- Article metadata (post.publish_date, post.last_modified, post.categories) -->
    <meta property="article:author" content="{safe_author}" />
{optional_tags_html}

    <!-- Twitter / X Card -->
    <meta name="twitter:card" content="summary_large_image" />
    <meta name="twitter:title" content="{safe_title}" />
    <meta name="twitter:description" content="{safe_description}" />
    <meta name="twitter:image" content="{safe_image_url}" />
    <meta name="twitter:image:alt" content="{safe_title}" />
</head>
<body>
    <h1>{safe_title}</h1>
    <p>{safe_description}</p>
</body>
</html>"""
    return HttpResponse(response_html)
