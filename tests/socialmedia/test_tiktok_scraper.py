import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from post.exc import PostNotFoundException
from socialmedia.exc import SocialMediaResponseException
from socialmedia.factory import get_tiktok_provider
from socialmedia.tiktok import TikTok
from socialmedia.tiktok_scraper import REHYDRATION_TAG, TikTokScraper, _parse_page

PAGE_PATH = (
    Path(__file__).resolve().parents[1]
    / "resources"
    / "tiktok_video_page_2026-12-19.html"
)
URL = "https://www.tiktok.com/@ftbltonali/video/7715494441859042599"


def _page(detail: dict) -> str:
    blob = json.dumps({"__DEFAULT_SCOPE__": {"webapp.video-detail": detail}})
    return f"<html><body>{REHYDRATION_TAG}{blob}</script></body></html>"


@pytest.fixture(scope="module")
def html() -> str:
    return PAGE_PATH.read_text(encoding="utf-8")


def test_parse_page_maps_tiktok_fields(html):
    post = _parse_page(html, URL)

    assert post.url == URL
    assert post.external_id == "7715494441859042599"
    assert post.author_username == "ftbltonali"
    assert post.author_nickname == "ftbltonali"
    assert post.caption == (
        "Bagging against Arsenal. #lucawilliamsbarnet #tottenham "
        "#footballedit #footballtiktok #spurs "
    )
    assert post.uploaded_at == datetime.fromtimestamp(1796403541, tz=UTC)
    assert post.duration_seconds == 19.0
    assert post.thumbnail_url is not None
    assert post.thumbnail_url.startswith("https://")
    assert post.views == 162900
    assert post.likes == 32200
    assert post.comments == 107
    assert post.shares == 1229
    assert post.saves == 2481


def test_parse_page_raises_not_found_for_missing_item():
    html = _page({"statusCode": 10204, "statusMsg": "item doesn't exist"})

    with pytest.raises(PostNotFoundException):
        _parse_page(html, URL)


def test_parse_page_raises_response_error_for_unknown_status():
    html = _page({"statusCode": 10101, "statusMsg": "something else"})

    with pytest.raises(SocialMediaResponseException):
        _parse_page(html, URL)


def test_parse_page_raises_response_error_without_embedded_data():
    with pytest.raises(SocialMediaResponseException):
        _parse_page("<html><body>captcha</body></html>", URL)


def test_parse_page_reads_legacy_sigi_state():
    item = {"id": "1", "desc": "hi", "stats": {"playCount": 5}}
    blob = json.dumps({"ItemModule": {"1": item}})
    html = f'<script id="SIGI_STATE" type="application/json">{blob}</script>'

    post = _parse_page(html, URL)

    assert post.external_id == "1"
    assert post.views == 5


def test_factory_selects_provider():
    assert isinstance(get_tiktok_provider("ensembledata"), TikTok)
    assert isinstance(get_tiktok_provider("scraper"), TikTokScraper)
    with pytest.raises(ValueError):
        get_tiktok_provider("nope")
