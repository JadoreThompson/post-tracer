import pytest

from .util import make_uploaded_at


@pytest.mark.asyncio(loop_scope="session")
async def test_fetch_post_analytics_returns_metrics_without_persisting(
    fastapi_client, fake_social_media
):
    uploaded_at = make_uploaded_at(days_ago=2)
    fake_social_media.uploaded_at = uploaded_at
    fake_social_media.views = 1234
    fake_social_media.likes = 56
    fake_social_media.comments = 7
    fake_social_media.shares = 8
    fake_social_media.saves = 9
    url = "https://www.tiktok.com/@creator/video/2000000001"

    response = await fastapi_client.post(
        "/api/v1/posts/analytics", json={"url": url}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["platform"] == "tiktok"
    assert body["url"] == url
    assert body["uploaded_at"].startswith(uploaded_at.isoformat()[:19])
    assert body["metrics"] == {
        "views": 1234,
        "likes": 56,
        "comments": 7,
        "shares": 8,
        "saves": 9,
    }
    assert fake_social_media.calls == [url]

    posts = await fastapi_client.get("/api/v1/posts/")
    assert posts.status_code == 200
    assert posts.json()["data"] == []


@pytest.mark.asyncio(loop_scope="session")
async def test_fetch_post_analytics_does_not_require_unique_url(
    fastapi_client,
):
    url = "https://www.tiktok.com/@creator/video/2000000002"

    first = await fastapi_client.post("/api/v1/posts/analytics", json={"url": url})
    second = await fastapi_client.post("/api/v1/posts/analytics", json={"url": url})

    assert first.status_code == 200
    assert second.status_code == 200


@pytest.mark.parametrize(
    "url",
    [
        "not-a-url",
        "https://example.com/@creator/video/123",
    ],
)
@pytest.mark.asyncio(loop_scope="session")
async def test_fetch_post_analytics_rejects_invalid_url(fastapi_client, url):
    response = await fastapi_client.post(
        "/api/v1/posts/analytics", json={"url": url}
    )

    assert response.status_code == 422


@pytest.mark.asyncio(loop_scope="session")
async def test_fetch_post_analytics_rejects_missing_url(fastapi_client):
    response = await fastapi_client.post("/api/v1/posts/analytics", json={})

    assert response.status_code == 422
