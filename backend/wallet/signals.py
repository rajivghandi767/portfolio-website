from __future__ import annotations

from typing import Any

from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from config.cache import schedule_cache_invalidation
from config.constants import CACHE_NAMESPACE_WALLET

from .models import Card


@receiver(post_save, sender=Card, dispatch_uid="wallet_card_save_invalidate")
@receiver(post_delete, sender=Card, dispatch_uid="wallet_card_delete_invalidate")
def invalidate_wallet_cache(**kwargs: Any) -> None:
    schedule_cache_invalidation(CACHE_NAMESPACE_WALLET)
