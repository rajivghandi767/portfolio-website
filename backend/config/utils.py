from __future__ import annotations

import socket
from contextlib import closing
from typing import Any, TypeVar

from django.db.models import Model, Q, QuerySet
from django.http import HttpRequest
from rest_framework.generics import get_object_or_404
from rest_framework.request import Request

_M = TypeVar("_M", bound=Model)


def is_service_available(
    host: str | None, port: int | str | None, timeout: int = 1
) -> bool:
    """
    Executes a socket connection test to verify if downstream services
    (like Postgres or Redis) are actively accepting connections.
    """
    if not host or not port:
        return False
    with closing(socket.socket(socket.AF_INET, socket.SOCK_STREAM)) as sock:
        sock.settimeout(timeout)
        try:
            return sock.connect_ex((host, int(port))) == 0
        except (socket.gaierror, TypeError, ValueError):
            return False


def get_object_by_pk_or_slug(queryset: QuerySet[_M], lookup: Any) -> _M:
    """
    Resolves a model instance from a queryset by numeric primary key or slug.
    """
    try:
        lookup_int = int(lookup)
        return get_object_or_404(queryset, Q(pk=lookup_int) | Q(slug=lookup))
    except (ValueError, TypeError):
        return get_object_or_404(queryset, slug=lookup)



def resolve_file_url(
    file_field: Any, request: HttpRequest | Request | None
) -> str | None:
    """Resolve an uploaded file field to an absolute URL when a request is present."""
    if not file_field or not hasattr(file_field, "url"):
        return None
    url = str(file_field.url)
    if request is not None:
        return request.build_absolute_uri(url)
    return url


def ensure_image_dimensions(
    instance: object,
    image_field_name: str,
    width_attr: str = "image_width",
    height_attr: str = "image_height",
) -> None:
    """
    Safely inspects an image file to guarantee that image_width and image_height
    are populated before persisting to the database, preventing subsequent remote
    storage downloads during model initialization.
    """
    file = getattr(instance, image_field_name, None)
    if not file:
        return

    current_w = getattr(instance, width_attr, None)
    current_h = getattr(instance, height_attr, None)
    if current_w and current_h:
        return

    try:
        from django.core.files.images import get_image_dimensions

        dims = get_image_dimensions(file)
        if dims and dims[0] and dims[1]:
            setattr(instance, width_attr, dims[0])
            setattr(instance, height_attr, dims[1])
    except Exception:
        pass

