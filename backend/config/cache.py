from __future__ import annotations

from collections.abc import Callable
from functools import wraps
from typing import Any, TypeVar, cast
from uuid import uuid4

from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.http import HttpRequest
from django.views.decorators.cache import cache_page

from config.constants import (
    CACHE_TOKEN_HEX_LENGTH,
    CACHE_VERSION_KEY_PREFIX,
    CACHE_VERSION_TTL,
)

_F = TypeVar("_F", bound=Callable[..., Any])


def _new_token() -> str:
    return uuid4().hex[:CACHE_TOKEN_HEX_LENGTH]


def _version_key(namespace: str) -> str:
    return f"{CACHE_VERSION_KEY_PREFIX}{namespace}"


def get_cache_namespace_token(namespace: str) -> str:
    """Return the active cache version token for a namespace, initializing it on miss."""
    key = _version_key(namespace)
    token = cache.get(key)
    if isinstance(token, str) and token:
        return token

    initial = _new_token()
    cache.add(key, initial, timeout=CACHE_VERSION_TTL)
    stored = cache.get(key)
    return stored if isinstance(stored, str) and stored else initial


def bump_cache_namespace(namespace: str) -> str:
    """Rotate a namespace's version token in O(1), invalidating its cached pages without touching sessions."""
    token = _new_token()
    cache.set(_version_key(namespace), token, timeout=CACHE_VERSION_TTL)
    return token


def schedule_cache_invalidation(*namespaces: str) -> None:
    """Invalidate one or more cache namespaces once the enclosing DB transaction commits."""
    unique_namespaces = tuple(dict.fromkeys(namespaces))

    def _invalidate() -> None:
        for namespace in unique_namespaces:
            bump_cache_namespace(namespace)

    transaction.on_commit(_invalidate)


def versioned_cache_page(
    namespace: str,
    timeout: int | None = None,
) -> Callable[[_F], _F]:
    """Wrap Django's `cache_page` with a namespace version prefix for immediate write-time invalidation."""

    def decorator(view_func: _F) -> _F:
        @wraps(view_func)
        def wrapped(request: HttpRequest, *args: Any, **kwargs: Any) -> Any:
            ttl = settings.CACHE_TTL if timeout is None else timeout
            if ttl <= 0:
                return view_func(request, *args, **kwargs)
            prefix = f"{namespace}_{get_cache_namespace_token(namespace)}"
            return cache_page(ttl, key_prefix=prefix)(view_func)(
                request, *args, **kwargs
            )

        return cast(_F, wrapped)

    return decorator
