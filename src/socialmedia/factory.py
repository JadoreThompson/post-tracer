from config import TIKTOK_PROVIDER
from socialmedia.base import SocialMedia
from socialmedia.tiktok import TikTok
from socialmedia.tiktok_scraper import TikTokScraper


def get_tiktok_provider(provider: str | None = None) -> SocialMedia:
    """Return the TikTok provider selected by ``TIKTOK_PROVIDER``."""
    name = (provider or TIKTOK_PROVIDER).lower()
    if name == "ensembledata":
        return TikTok()
    if name == "scraper":
        return TikTokScraper()
    raise ValueError(
        f"Unknown TIKTOK_PROVIDER {name!r}, expected 'ensembledata' or 'scraper'"
    )
