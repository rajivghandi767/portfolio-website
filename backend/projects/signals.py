from __future__ import annotations

from typing import Any

from django.db.models.signals import m2m_changed, post_delete, post_save
from django.dispatch import receiver

from config.cache import schedule_cache_invalidation
from config.constants import CACHE_M2M_MUTATION_ACTIONS, CACHE_NAMESPACE_PROJECTS

from .models import Project, Tag


@receiver(post_save, sender=Project, dispatch_uid="project_save_invalidate")
@receiver(post_delete, sender=Project, dispatch_uid="project_delete_invalidate")
@receiver(post_save, sender=Tag, dispatch_uid="project_tag_save_invalidate")
@receiver(post_delete, sender=Tag, dispatch_uid="project_tag_delete_invalidate")
def invalidate_projects_cache(**kwargs: Any) -> None:
    schedule_cache_invalidation(CACHE_NAMESPACE_PROJECTS)


@receiver(
    m2m_changed,
    sender=Project.tags.through,
    dispatch_uid="project_tags_m2m_invalidate",
)
def invalidate_projects_cache_on_m2m(action: str, **kwargs: Any) -> None:
    if action in CACHE_M2M_MUTATION_ACTIONS:
        schedule_cache_invalidation(CACHE_NAMESPACE_PROJECTS)
