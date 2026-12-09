from __future__ import annotations

from typing import Any

from django.db import models
from django_ckeditor_5.fields import CKEditor5Field


class Card(models.Model):
    """Credit card showcased in the Wallet section with CKEditor5 rich-text description."""
    card_name = models.CharField(max_length=100)
    description = CKEditor5Field("Text", config_name="default")
    annual_fee = models.CharField(("Annual Fee"), max_length=20, blank=True)
    referral_link = models.URLField(("Referral Link"), blank=True)
    image_width = models.PositiveIntegerField(null=True, blank=True)
    image_height = models.PositiveIntegerField(null=True, blank=True)
    image = models.ImageField(
        upload_to="card_images/",
        blank=True,
        null=True,
        width_field="image_width",
        height_field="image_height",
    )
    order = models.PositiveIntegerField(
        default=0, help_text="Set the display order of cards."
    )

    class Meta:
        ordering = ["order"]

    def __str__(self) -> str:
        return self.card_name

    def save(self, *args: Any, **kwargs: Any) -> None:
        from config.utils import ensure_image_dimensions

        ensure_image_dimensions(self, "image")
        super().save(*args, **kwargs)

