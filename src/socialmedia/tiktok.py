import logging
from datetime import UTC, datetime
from typing import Any

import aiohttp

from config import ENSEMBLE_DATA_API_KEY
from post.exc import PostNotFoundException
from socialmedia.base import SocialMedia
from socialmedia.exc import (
    SocialMediaRequestException,
)
from socialmedia.schema import SocialMediaPost

logger = logging.getLogger(__name__)

ENSEMBLE_DATA_BASE_URL = "https://ensembledata.com/apis"
TIKTOK_POST_INFO_ENDPOINT = "/tt/post/info"


def _parse_int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _parse_post(payload: dict[str, Any], url: str) -> SocialMediaPost:
    data = payload.get("data")
    if isinstance(data, list):
        post = data[0] if data else None
    elif isinstance(data, dict):
        post = data
    else:
        post = None

    if not isinstance(post, dict):
        logger.error("Ensemble Data returned no TikTok post %s", payload)
        raise PostNotFoundException("Failed to find post")

    statistics = post.get("statistics") or {}
    author = post.get("author") or {}
    video = post.get("video") or {}

    create_time = post.get("create_time")
    uploaded_at = None
    if create_time:
        uploaded_at = datetime.fromtimestamp(_parse_int(create_time), tz=UTC)

    duration_ms = video.get("duration") or post.get("duration")
    duration_seconds = (
        _parse_int(duration_ms) / 1000 if duration_ms is not None else None
    )

    cover = video.get("cover") or {}
    cover_urls = cover.get("url_list") if isinstance(cover, dict) else None
    thumbnail_url = cover_urls[0] if cover_urls else None

    external_id = str(post.get("aweme_id") or post.get("group_id") or "")

    return SocialMediaPost(
        external_id=external_id,
        url=url,
        author_username=author.get("unique_id"),
        author_nickname=author.get("nickname"),
        caption=post.get("desc"),
        uploaded_at=uploaded_at,
        duration_seconds=duration_seconds,
        thumbnail_url=thumbnail_url,
        views=_parse_int(statistics.get("play_count")),
        likes=_parse_int(statistics.get("digg_count")),
        comments=_parse_int(statistics.get("comment_count")),
        shares=_parse_int(statistics.get("share_count")),
        saves=_parse_int(statistics.get("collect_count")),
    )


class TikTok(SocialMedia):
    """TikTok provider backed by the Ensemble Data API."""

    def __init__(
        self,
        token: str | None = None,
        *,
        new_version: bool = False,
        download_video: bool = False,
    ):
        self._token = token or ENSEMBLE_DATA_API_KEY
        self._new_version = new_version
        self._download_video = download_video

    async def get_post(self, url: str) -> SocialMediaPost:
        if not self._token:
            raise SocialMediaRequestException("ENSEMBLE_DATA_API_KEY is not set")

        endpoint = f"{ENSEMBLE_DATA_BASE_URL}{TIKTOK_POST_INFO_ENDPOINT}"
        params = {
            "url": url,
            "token": self._token,
            "new_version": str(self._new_version).lower(),
            "download_video": str(self._download_video).lower(),
        }

        async with aiohttp.ClientSession() as sess:
            async with sess.get(endpoint, params=params) as rsp:
                data = await rsp.json()

                if not rsp.ok:
                    logger.error(
                        "Failed to fetch TikTok post info: %s\n%s",
                        rsp.status,
                        data,
                    )
                    raise SocialMediaRequestException(
                        f"Failed to fetch TikTok post info: {rsp.status} {data}"
                    )

        return _parse_post(data, url)
