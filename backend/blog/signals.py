from __future__ import annotations

from typing import Any

from django.db.models.signals import m2m_changed, post_delete, post_save
from django.dispatch import receiver

from config.cache import schedule_cache_invalidation
from config.constants import CACHE_M2M_MUTATION_ACTIONS, CACHE_NAMESPACE_BLOG

from .models import Category, Post


@receiver(post_save, sender=Post, dispatch_uid="blog_post_save_invalidate")
@receiver(post_delete, sender=Post, dispatch_uid="blog_post_delete_invalidate")
@receiver(post_save, sender=Category, dispatch_uid="blog_category_save_invalidate")
@receiver(post_delete, sender=Category, dispatch_uid="blog_category_delete_invalidate")
def invalidate_blog_cache(**kwargs: Any) -> None:
    schedule_cache_invalidation(CACHE_NAMESPACE_BLOG)


@receiver(
    m2m_changed,
    sender=Post.categories.through,
    dispatch_uid="blog_post_categories_m2m_invalidate",
)
def invalidate_blog_cache_on_m2m(action: str, **kwargs: Any) -> None:
    if action in CACHE_M2M_MUTATION_ACTIONS:
        schedule_cache_invalidation(CACHE_NAMESPACE_BLOG)
