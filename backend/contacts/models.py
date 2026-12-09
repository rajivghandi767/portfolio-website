from __future__ import annotations

from http import HTTPStatus
import logging
from typing import Any

import requests
from django.db import models
from django.utils import timezone
from django.conf import settings

from config.constants import (
    DISCORD_EMBED_COLOR_SUCCESS,
    DISCORD_MESSAGE_PREVIEW_LENGTH,
    DISCORD_WEBHOOK_TIMEOUT,
)

logger = logging.getLogger(__name__)


class Contact(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    message = models.TextField()
    created_at = models.DateTimeField(default=timezone.now)
    is_read = models.BooleanField(default=False)

    def __str__(self) -> str:
        return f"Message from {self.name} ({self.created_at.strftime('%Y-%m-%d')})"

    class Meta:
        ordering = ["-created_at"]  # Newest messages first

    def send_notifications(self) -> dict[str, bool]:
        """
        Send all relevant notifications (Discord) for this contact.
        Returns a dictionary of notification statuses.
        """
        discord_sent = self._send_discord_notification()

        return {"discord": discord_sent}

    def _get_site_url(self) -> str:
        return getattr(settings, "SITE_URL", "https://rajivwallace.com")

    def _send_discord_notification(self) -> bool:
        webhook_url: str | None = getattr(settings, "DISCORD_WEBHOOK_URL", None)
        
        # Log to console in local development when webhook is unset
        if getattr(settings, "DEBUG", False) and not webhook_url:
            logger.info(
                "Local dev contact submission from %s <%s>: %s",
                self.name,
                self.email,
                self.message[:DISCORD_MESSAGE_PREVIEW_LENGTH],
            )
            return True

        if not webhook_url:
            logger.warning("Discord webhook URL not configured")
            return False

        try:
            embed: dict[str, Any] = {
                "title": "🔔 New Contact Form Submission",
                "color": DISCORD_EMBED_COLOR_SUCCESS,
                "fields": [
                    {"name": "👤 Name", "value": self.name, "inline": True},
                    {"name": "📧 Email", "value": self.email, "inline": True},
                    {
                        "name": "💬 Message",
                        "value": self.message[:DISCORD_MESSAGE_PREVIEW_LENGTH]
                        + (
                            "..."
                            if len(self.message) > DISCORD_MESSAGE_PREVIEW_LENGTH
                            else ""
                        ),
                        "inline": False,
                    },
                ],
                "footer": {"text": "Portfolio Website Contact Form"},
                "timestamp": self.created_at.isoformat(),
            }

            payload: dict[str, Any] = {
                "username": "Portfolio Bot",
                "avatar_url": f"{self._get_site_url()}/static/images/bot-avatar.png",
                "embeds": [embed],
                "allowed_mentions": {"parse": []},
            }

            response = requests.post(
                webhook_url, json=payload, timeout=DISCORD_WEBHOOK_TIMEOUT
            )
            if response.status_code == HTTPStatus.NO_CONTENT:
                logger.info("Discord notification sent successfully")
                return True
            else:
                logger.error(
                    f"Discord webhook failed with status {response.status_code}: {response.text}"
                )
                return False

        except Exception as e:
            logger.error(f"Error sending Discord notification: {str(e)}")
            return False
