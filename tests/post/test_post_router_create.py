import uuid

import pytest

from .util import (
    POST_RESPONSE_FIELDS,
    create_campaign_for_posts,
    create_post,
    make_post_payload,
)


@pytest.mark.asyncio(loop_scope="session")
async def test_create_post_returns_created_post(fastapi_client):
    campaign = await create_campaign_for_posts(fastapi_client)
    payload = make_post_payload(uuid.UUID(campaign["id"]))

    response = await fastapi_client.post("/api/v1/posts/", json=payload)

    assert response.status_code == 201
    post = response.json()
    assert set(post) == POST_RESPONSE_FIELDS
    assert post["campaign_id"] == campaign["id"]
    assert post["platform"] == payload["platform"]
    assert post["url"] == payload["url"]

    stored = await fastapi_client.get(f"/api/v1/posts/{post['id']}")
    assert stored.status_code == 200
    assert stored.json() == post


@pytest.mark.asyncio(loop_scope="session")
@pytest.mark.parametrize(
    "platform",
    ["tiktok", "instagram", "youtube", "facebook", "x", "threads"],
)
async def test_create_post_accepts_supported_platforms(fastapi_client, platform):
    campaign = await create_campaign_for_posts(fastapi_client)
    post = await create_post(
        fastapi_client, uuid.UUID(campaign["id"]), platform=platform
    )

    assert post["platform"] == platform


@pytest.mark.asyncio(loop_scope="session")
async def test_create_post_returns_404_when_campaign_missing(fastapi_client):
    response = await fastapi_client.post(
        "/api/v1/posts/",
        json=make_post_payload(uuid.uuid4()),
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Campaign not found"}


@pytest.mark.asyncio(loop_scope="session")
async def test_create_post_rejects_duplicate_url_in_same_campaign(
    fastapi_client,
):
    campaign = await create_campaign_for_posts(fastapi_client)
    url = "https://www.tiktok.com/@creator/video/duplicate"
    await create_post(fastapi_client, uuid.UUID(campaign["id"]), url=url)

    response = await fastapi_client.post(
        "/api/v1/posts/",
        json=make_post_payload(uuid.UUID(campaign["id"]), url=url),
    )

    assert response.status_code == 409
    assert response.json() == {"detail": "Post already exists"}


@pytest.mark.asyncio(loop_scope="session")
async def test_create_post_allows_same_url_in_different_campaigns(
    fastapi_client,
):
    first = await create_campaign_for_posts(fastapi_client)
    second = await create_campaign_for_posts(fastapi_client)
    url = "https://www.tiktok.com/@creator/video/shared"

    first_post = await create_post(fastapi_client, uuid.UUID(first["id"]), url=url)
    second_post = await create_post(
        fastapi_client, uuid.UUID(second["id"]), url=url
    )

    assert first_post["url"] == second_post["url"] == url
    assert first_post["campaign_id"] == first["id"]
    assert second_post["campaign_id"] == second["id"]


@pytest.mark.asyncio(loop_scope="session")
async def test_create_post_rejects_unknown_platform(fastapi_client):
    campaign = await create_campaign_for_posts(fastapi_client)

    response = await fastapi_client.post(
        "/api/v1/posts/",
        json=make_post_payload(
            uuid.UUID(campaign["id"]), platform="myspace"
        ),
    )

    assert response.status_code == 422


@pytest.mark.asyncio(loop_scope="session")
async def test_create_post_rejects_invalid_url(fastapi_client):
    campaign = await create_campaign_for_posts(fastapi_client)

    response = await fastapi_client.post(
        "/api/v1/posts/",
        json=make_post_payload(uuid.UUID(campaign["id"]), url="not-a-url"),
    )

    assert response.status_code == 422


@pytest.mark.asyncio(loop_scope="session")
async def test_create_post_rejects_missing_fields(fastapi_client):
    response = await fastapi_client.post("/api/v1/posts/", json={})

    assert response.status_code == 422


@pytest.mark.asyncio(loop_scope="session")
async def test_create_post_rejects_missing_uploaded_at(fastapi_client):
    campaign = await create_campaign_for_posts(fastapi_client)
    payload = make_post_payload(uuid.UUID(campaign["id"]))
    del payload["uploaded_at"]

    response = await fastapi_client.post("/api/v1/posts/", json=payload)

    assert response.status_code == 422
