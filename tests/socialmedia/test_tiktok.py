import copy
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from post.exc import PostNotFoundException
from socialmedia.tiktok import _parse_post

RESPONSE_PATH = (
    Path(__file__).resolve().parents[1]
    / "resources"
    / "ensembledata_tt_post_info_full_2026-12-14.json"
)


@pytest.fixture(scope="module")
def payload() -> dict:
    with RESPONSE_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def test_parse_post_maps_tiktok_fields(payload):
    url = "https://www.tiktok.com/@ftbltonali/video/7715494441859042599"

    post = _parse_post(payload, url)

    assert post.url == url
    assert post.external_id == "7715494441859042599"
    assert post.author_username == "ftbltonali"
    assert post.author_nickname == "ftbltonali"
    assert post.caption == (
        "Bagging against Arsenal. #lucawilliamsbarnet #tottenham "
        "#footballedit #footballtiktok #spurs "
    )
    assert post.uploaded_at == datetime.fromtimestamp(1796403541, tz=UTC)
    assert post.duration_seconds == pytest.approx(19.667)
    assert post.thumbnail_url is not None
    assert post.thumbnail_url.startswith("https://")
    assert post.views == 153576
    assert post.likes == 31374
    assert post.comments == 110
    assert post.shares == 1202
    assert post.saves == 2421


def test_parse_post_accepts_single_data_object(payload):
    single_payload = copy.deepcopy(payload)
    single_payload["data"] = single_payload["data"][0]

    post = _parse_post(
        single_payload,
        "https://www.tiktok.com/@ftbltonali/video/7715494441859042599",
    )

    assert post.external_id == "7715494441859042599"
    assert post.views == 153576


def test_parse_post_raises_when_no_post_returned():
    with pytest.raises(PostNotFoundException) as exc_info:
        _parse_post({"data": []}, "https://www.tiktok.com/@creator/video/1")

    assert str(exc_info.value) == "Failed to find post"
