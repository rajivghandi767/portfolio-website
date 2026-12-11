from __future__ import annotations

# Blog preview token expiration (2 hours in seconds)
PREVIEW_TOKEN_MAX_AGE = 7200

# API pagination/limit guardrails
MAX_QUERY_LIMIT = 100

# Redis cache namespace versioning (O(1) write-time invalidation without flushing sessions)
CACHE_NAMESPACE_BLOG = "blog"
CACHE_NAMESPACE_INFO = "info"
CACHE_NAMESPACE_PROJECTS = "projects"
CACHE_NAMESPACE_WALLET = "wallet"
CACHE_VERSION_KEY_PREFIX = "portfolio_cache_ver:"
CACHE_VERSION_TTL = 60 * 60 * 24 * 30  # 30 days (far exceeds CACHE_TTL)
CACHE_TOKEN_HEX_LENGTH = 12
CACHE_M2M_MUTATION_ACTIONS = frozenset({"post_add", "post_remove", "post_clear"})

# SEO & Open Graph metadata constants
SEO_DESCRIPTION_MAX_LENGTH = 160
OG_IMAGE_WIDTH = 1200
OG_IMAGE_HEIGHT = 630

# Image & file size display constants
WEBP_QUALITY = 85
BYTES_PER_KB = 1024
BYTES_PER_MB = 1024 * 1024

# Profile validation & admin display constants
MIN_BIO_LENGTH = 10
BIO_PREVIEW_MAX_LENGTH = 100

# Contact form & Discord notification constants
MAX_CONTACT_MESSAGE_LENGTH = 2000
DISCORD_MESSAGE_PREVIEW_LENGTH = 1000
DISCORD_WEBHOOK_TIMEOUT = 10
DISCORD_EMBED_COLOR_SUCCESS = 0x00FF00
