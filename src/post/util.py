import re

from .enums import Platform
from .exc import UnsupportedPlatformException

# Ordered list of (URL regex, platform). Add new platforms here as they are supported.
PLATFORM_URL_PATTERNS: list[tuple[re.Pattern[str], Platform]] = [
    (
        re.compile(
            r"^https?://(?:www\.|m\.)?tiktok\.com/@[\w.]+/video/\d+(?:[/?#].*)?$",
            re.IGNORECASE,
        ),
        Platform.TIKTOK,
    ),
]


def detect_platform(url: str) -> Platform:
    """Return the platform matching the URL, or raise if none are supported."""
    for pattern, platform in PLATFORM_URL_PATTERNS:
        if pattern.match(url):
            return platform

    supported = ", ".join(
        platform.value for _, platform in PLATFORM_URL_PATTERNS
    )
    raise UnsupportedPlatformException(supported)
