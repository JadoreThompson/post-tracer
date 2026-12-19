import json
import logging
from datetime import UTC, datetime
from typing import Any

import aiohttp

from post.exc import PostNotFoundException
from socialmedia.base import SocialMedia
from socialmedia.exc import SocialMediaRequestException, SocialMediaResponseException
from socialmedia.schema import SocialMediaPost

logger = logging.getLogger(__name__)

REHYDRATION_TAG = (
    '<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__" type="application/json">'
)
SIGI_STATE_TAG = '<script id="SIGI_STATE" type="application/json">'

STATUS_OK = 0
STATUS_ITEM_NOT_FOUND = 10204

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;q=0.9,"
        "image/avif,image/webp,*/*;q=0.8"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def _parse_int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _extract_json(html: str, tag: str) -> dict[str, Any] | None:
    start = html.find(tag)
    if start == -1:
        return None
    start += len(tag)
    end = html.find("</script>", start)
    if end == -1:
        return None
    try:
        return json.loads(html[start:end])
    except json.JSONDecodeError:
        return None


def _extract_item(html: str) -> dict[str, Any]:
    """Return the ``itemStruct`` embedded in a TikTok video page."""
    data = _extract_json(html, REHYDRATION_TAG)
    if data is not None:
        detail = (data.get("__DEFAULT_SCOPE__") or {}).get("webapp.video-detail")
        if not isinstance(detail, dict):
            raise SocialMediaResponseException(
                "TikTok page has no video detail data"
            )

        status_code = _parse_int(detail.get("statusCode"))
        if status_code == STATUS_ITEM_NOT_FOUND:
            raise PostNotFoundException("Failed to find post")
        if status_code != STATUS_OK:
            raise SocialMediaResponseException(
                f"TikTok returned status {status_code}: {detail.get('statusMsg')}"
            )

        item = (detail.get("itemInfo") or {}).get("itemStruct")
        if not isinstance(item, dict):
            raise PostNotFoundException("Failed to find post")
        return item

    # Legacy page format
    data = _extract_json(html, SIGI_STATE_TAG)
    if data is not None:
        items = data.get("ItemModule") or {}
        item = next(iter(items.values()), None)
        if not isinstance(item, dict):
            raise PostNotFoundException("Failed to find post")
        return item

    # No embedded data usually means a captcha / bot-check page
    raise SocialMediaResponseException("TikTok page contained no post data")


def _parse_page(html: str, url: str) -> SocialMediaPost:
    item = _extract_item(html)

    stats = item.get("statsV2") or item.get("stats") or {}
    author = item.get("author") or {}
    video = item.get("video") or {}

    create_time = _parse_int(item.get("createTime"))
    uploaded_at = datetime.fromtimestamp(create_time, tz=UTC) if create_time else None

    duration = video.get("duration")
    duration_seconds = float(duration) if duration is not None else None

    thumbnail_url = video.get("cover") or video.get("originCover") or None

    return SocialMediaPost(
        external_id=str(item.get("id") or ""),
        url=url,
        author_username=author.get("uniqueId"),
        author_nickname=author.get("nickname"),
        caption=item.get("desc"),
        uploaded_at=uploaded_at,
        duration_seconds=duration_seconds,
        thumbnail_url=thumbnail_url,
        views=_parse_int(stats.get("playCount")),
        likes=_parse_int(stats.get("diggCount")),
        comments=_parse_int(stats.get("commentCount")),
        shares=_parse_int(stats.get("shareCount")),
        saves=_parse_int(stats.get("collectCount")),
    )


class TikTokScraper(SocialMedia):
    """TikTok provider that reads the data embedded in the public video page."""

    def __init__(self, *, timeout: float = 20.0):
        self._timeout = aiohttp.ClientTimeout(total=timeout)

    async def get_post(self, url: str) -> SocialMediaPost:
        try:
            async with aiohttp.ClientSession(
                headers=DEFAULT_HEADERS, timeout=self._timeout
            ) as sess:
                # Redirects are followed, so short links (vm.tiktok.com) resolve
                async with sess.get(url) as rsp:
                    html = await rsp.text()
                    if not rsp.ok:
                        logger.error(
                            "Failed to fetch TikTok page %s: %s", url, rsp.status
                        )
                        raise SocialMediaRequestException(
                            f"Failed to fetch TikTok page: {rsp.status}"
                        )
        except aiohttp.ClientError as e:
            raise SocialMediaRequestException(
                f"Failed to fetch TikTok page: {e}"
            ) from e

        return _parse_page(html, url)
