import uuid

import pytest

from .util import create_campaign_for_posts, create_post, make_uploaded_at


@pytest.mark.asyncio(loop_scope="session")
async def test_update_post_changes_url(fastapi_client):
    campaign = await create_campaign_for_posts(fastapi_client)
    created = await create_post(fastapi_client, uuid.UUID(campaign["id"]))

    new_url = "https://www.tiktok.com/@creator/video/updated"
    response = await fastapi_client.patch(
        f"/api/v1/posts/{created['id']}",
        json={"url": new_url},
    )

    assert response.status_code == 200
    updated = response.json()
    assert updated["url"] == new_url
    assert updated["platform"] == created["platform"]

    stored = await fastapi_client.get(f"/api/v1/posts/{created['id']}")
    assert stored.status_code == 200
    assert stored.json() == updated


@pytest.mark.asyncio(loop_scope="session")
async def test_update_post_changes_platform_and_uploaded_at(fastapi_client):
    campaign = await create_campaign_for_posts(fastapi_client)
    created = await create_post(fastapi_client, uuid.UUID(campaign["id"]))

    uploaded_at = make_uploaded_at(days_ago=7).isoformat()
    response = await fastapi_client.patch(
        f"/api/v1/posts/{created['id']}",
        json={"platform": "instagram", "uploaded_at": uploaded_at},
    )

    assert response.status_code == 200
    updated = response.json()
    assert updated["platform"] == "instagram"
    assert updated["uploaded_at"].startswith(uploaded_at[:19])


@pytest.mark.asyncio(loop_scope="session")
async def test_update_post_moves_it_to_another_campaign(fastapi_client):
    first = await create_campaign_for_posts(fastapi_client)
    second = await create_campaign_for_posts(fastapi_client)
    created = await create_post(fastapi_client, uuid.UUID(first["id"]))

    response = await fastapi_client.patch(
        f"/api/v1/posts/{created['id']}",
        json={"campaign_id": second["id"]},
    )

    assert response.status_code == 200
    assert response.json()["campaign_id"] == second["id"]


@pytest.mark.asyncio(loop_scope="session")
async def test_update_post_keeps_fields_when_body_is_empty(fastapi_client):
    campaign = await create_campaign_for_posts(fastapi_client)
    created = await create_post(fastapi_client, uuid.UUID(campaign["id"]))

    response = await fastapi_client.patch(
        f"/api/v1/posts/{created['id']}", json={}
    )

    assert response.status_code == 200
    assert response.json() == created


@pytest.mark.asyncio(loop_scope="session")
async def test_update_post_returns_404_when_missing(fastapi_client):
    response = await fastapi_client.patch(
        f"/api/v1/posts/{uuid.uuid4()}",
        json={"platform": "instagram"},
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Post not found"}


@pytest.mark.asyncio(loop_scope="session")
async def test_update_post_returns_404_when_campaign_missing(fastapi_client):
    campaign = await create_campaign_for_posts(fastapi_client)
    created = await create_post(fastapi_client, uuid.UUID(campaign["id"]))

    response = await fastapi_client.patch(
        f"/api/v1/posts/{created['id']}",
        json={"campaign_id": str(uuid.uuid4())},
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Campaign not found"}


@pytest.mark.asyncio(loop_scope="session")
async def test_update_post_rejects_duplicate_url_in_same_campaign(
    fastapi_client,
):
    campaign = await create_campaign_for_posts(fastapi_client)
    campaign_id = uuid.UUID(campaign["id"])
    url = "https://www.tiktok.com/@creator/video/taken"
    await create_post(fastapi_client, campaign_id, url=url)
    second = await create_post(fastapi_client, campaign_id)

    response = await fastapi_client.patch(
        f"/api/v1/posts/{second['id']}",
        json={"url": url},
    )

    assert response.status_code == 409
    assert response.json() == {"detail": "Post already exists"}


@pytest.mark.asyncio(loop_scope="session")
async def test_update_post_rejects_moving_to_campaign_with_same_url(
    fastapi_client,
):
    first = await create_campaign_for_posts(fastapi_client)
    second = await create_campaign_for_posts(fastapi_client)
    url = "https://www.tiktok.com/@creator/video/shared"
    await create_post(fastapi_client, uuid.UUID(first["id"]), url=url)
    second_post = await create_post(
        fastapi_client, uuid.UUID(second["id"]), url=url
    )

    response = await fastapi_client.patch(
        f"/api/v1/posts/{second_post['id']}",
        json={"campaign_id": first["id"]},
    )

    assert response.status_code == 409
    assert response.json() == {"detail": "Post already exists"}


@pytest.mark.asyncio(loop_scope="session")
async def test_update_post_rejects_invalid_url(fastapi_client):
    campaign = await create_campaign_for_posts(fastapi_client)
    created = await create_post(fastapi_client, uuid.UUID(campaign["id"]))

    response = await fastapi_client.patch(
        f"/api/v1/posts/{created['id']}",
        json={"url": "not-a-url"},
    )

    assert response.status_code == 422


@pytest.mark.asyncio(loop_scope="session")
async def test_update_post_rejects_unknown_platform(fastapi_client):
    campaign = await create_campaign_for_posts(fastapi_client)
    created = await create_post(fastapi_client, uuid.UUID(campaign["id"]))

    response = await fastapi_client.patch(
        f"/api/v1/posts/{created['id']}",
        json={"platform": "myspace"},
    )

    assert response.status_code == 422


@pytest.mark.asyncio(loop_scope="session")
async def test_update_post_rejects_invalid_id(fastapi_client):
    response = await fastapi_client.patch(
        "/api/v1/posts/not-a-uuid",
        json={"platform": "instagram"},
    )

    assert response.status_code == 422
