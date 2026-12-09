from __future__ import annotations

import logging
from typing import Any
from django.db import models, transaction
from django.core.exceptions import ValidationError

from config.constants import BYTES_PER_KB, BYTES_PER_MB, MIN_BIO_LENGTH

logger = logging.getLogger(__name__)


class Info(models.Model):
    site_header = models.CharField(
        max_length=100,
        default="Portfolio Website",
        help_text="Site Header - Full Name, Site Title, etc.",
    )
    professional_title = models.CharField(
        max_length=100,
        default="Software Developer",
        help_text="Professional Title (displayed under Site Header)",
    )
    image_width = models.PositiveIntegerField(null=True, blank=True)
    image_height = models.PositiveIntegerField(null=True, blank=True)
    profile_photo = models.ImageField(
        upload_to="profile_photos/",
        blank=True,
        null=True,
        width_field="image_width",
        height_field="image_height",
    )
    greeting = models.CharField(
        max_length=100, default="Hello!", help_text="Homepage Greeting"
    )
    bio = models.TextField(help_text="Bio")
    github = models.URLField(
        blank=True, null=True, help_text="GitHub Profile URL (optional)"
    )
    linkedin = models.URLField(
        blank=True, null=True, help_text="Linkedin Profile URL (optional)"
    )
    substack = models.URLField(
        blank=True, null=True, help_text="Substack Profile URL (optional)"
    )
    email = models.EmailField(blank=True, null=True, help_text="Public Contact Email")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Profile Information"
        verbose_name_plural = "Profile Information"
        ordering = ["-updated_at"]

    def __str__(self) -> str:
        return f"Profile - {self.greeting}"

    def clean(self) -> None:
        super().clean()
        if self.github and not self.github.startswith(("http://", "https://")):
            raise ValidationError(
                {"github": "GitHub URL must start with http:// or https://"}
            )
        if self.linkedin and not self.linkedin.startswith(("http://", "https://")):
            raise ValidationError(
                {"linkedin": "Linkedin URL must start with http:// or https://"}
            )
        if self.substack and not self.substack.startswith(("http://", "https://")):
            raise ValidationError(
                {"substack": "Substack URL must start with http:// or https://"}
            )
        if len(self.bio) < MIN_BIO_LENGTH:
            raise ValidationError(
                {"bio": f"Bio must be at least {MIN_BIO_LENGTH} characters long."}
            )

    def save(self, *args: Any, **kwargs: Any) -> None:  # type: ignore[override]
        is_new = self.pk is None
        try:
            self.full_clean()
            from config.utils import ensure_image_dimensions

            ensure_image_dimensions(self, "profile_photo")
            super().save(*args, **kwargs)  # type: ignore[arg-type]
            action = "created" if is_new else "updated"
            logger.info(f"Info object {action}: {self.greeting}")
        except Exception as e:
            logger.error(f"Error saving Info object: {str(e)}", exc_info=True)
            raise


    @property
    def has_profile_photo(self) -> bool:
        return bool(self.profile_photo)

    @property
    def profile_photo_url(self) -> str | None:
        if self.profile_photo:
            try:
                return self.profile_photo.url
            except Exception:
                return None
        return None


class Resume(models.Model):
    file = models.FileField(upload_to="resumes/", blank=True, null=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(
        default=True, help_text="Only one resume can be active at a time"
    )

    class Meta:
        verbose_name = "Resume"
        verbose_name_plural = "Resume Uploads"
        ordering = ["-uploaded_at"]

    def __str__(self) -> str:
        status = "ACTIVE" if self.is_active else "Inactive"
        if self.file:
            return f"Resume - {self.file.name} ({status})"
        return f"Resume - (No file) ({status})"

    def clean(self) -> None:
        super().clean()
        if not self.file:
            raise ValidationError({"file": "Resume file is required."})

    def save(self, *args: Any, **kwargs: Any) -> None:  # type: ignore[override]
        is_new = self.pk is None
        try:
            self.full_clean()
            with transaction.atomic():
                if self.is_active:
                    Resume.objects.exclude(pk=self.pk).update(is_active=False)
                    logger.info(
                        "Deactivated other resumes for new active resume: %s",
                        self.file.name if self.file else "N/A",
                    )
                super().save(*args, **kwargs)  # type: ignore[arg-type]
            action = "uploaded" if is_new else "updated"
            logger.info(
                "Resume %s: %s (Active: %s)",
                action,
                self.file.name if self.file else "N/A",
                self.is_active,
            )
        except Exception as e:
            logger.error("Error saving Resume object: %s", e, exc_info=True)
            raise

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:  # type: ignore[override]
        filename = self.file.name if self.file else "Unknown file"
        try:
            result = super().delete(*args, **kwargs)  # type: ignore[arg-type]
            logger.info(f"Resume deleted: {filename}")
            return result
        except Exception as e:
            logger.error(f"Error deleting Resume object: {str(e)}", exc_info=True)
            raise

    @property
    def download_filename(self) -> str:
        """Returns the filename to be used when downloading the resume."""
        return "Rajiv_Wallace_Resume.pdf"

    @property
    def file_size_display(self) -> str:
        if self.file and self.file.size:
            size: int = self.file.size
            if size < BYTES_PER_KB:
                return f"{size} bytes"
            if size < BYTES_PER_MB:
                return f"{size / BYTES_PER_KB:.1f} KB"
            return f"{size / BYTES_PER_MB:.1f} MB"
        return "Unknown size"

    @property
    def is_file_accessible(self) -> bool:
        return bool(self.file)

    @property
    def file_url(self) -> str | None:
        if self.file:
            try:
                return self.file.url
            except Exception:
                return None
        return None

    @classmethod
    def get_active_resume(cls) -> Resume | None:
        try:
            return cls.objects.filter(is_active=True).latest("uploaded_at")
        except cls.DoesNotExist:
            return None

    @classmethod
    def activate_resume(cls, resume_id: int) -> Resume:
        try:
            with transaction.atomic():
                resume = cls.objects.get(pk=resume_id)
                resume.is_active = True
                resume.save()
            logger.info(
                "Resume activated: %s", resume.file.name if resume.file else "N/A"
            )
            return resume
        except cls.DoesNotExist:
            logger.error("Resume with ID %s not found", resume_id)
            raise ValidationError(f"Resume with ID {resume_id} not found")
        except Exception as e:
            logger.error("Error activating resume: %s", e)
            raise
