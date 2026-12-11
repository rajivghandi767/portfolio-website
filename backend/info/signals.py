from __future__ import annotations

from typing import Any

from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from config.cache import schedule_cache_invalidation
from config.constants import CACHE_NAMESPACE_BLOG, CACHE_NAMESPACE_INFO

from .models import Info, Resume


@receiver(post_save, sender=Info, dispatch_uid="info_save_invalidate")
@receiver(post_delete, sender=Info, dispatch_uid="info_delete_invalidate")
def invalidate_info_and_seo_author_cache(**kwargs: Any) -> None:
    # seo_blog_post reads Info.site_header for article:author / og:site_name.
    schedule_cache_invalidation(CACHE_NAMESPACE_INFO, CACHE_NAMESPACE_BLOG)


@receiver(post_save, sender=Resume, dispatch_uid="resume_save_invalidate")
@receiver(post_delete, sender=Resume, dispatch_uid="resume_delete_invalidate")
def invalidate_resume_cache(**kwargs: Any) -> None:
    schedule_cache_invalidation(CACHE_NAMESPACE_INFO)
