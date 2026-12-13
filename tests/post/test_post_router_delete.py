import uuid

import pytest

from .util import create_campaign_for_posts, create_post


@pytest.mark.asyncio(loop_scope="session")
async def test_delete_post_removes_post(fastapi_client):
    campaign = await create_campaign_for_posts(fastapi_client)
    created = await create_post(fastapi_client, uuid.UUID(campaign["id"]))

    response = await fastapi_client.delete(f"/api/v1/posts/{created['id']}")

    assert response.status_code == 204
    assert response.content == b""

    stored = await fastapi_client.get(f"/api/v1/posts/{created['id']}")
    assert stored.status_code == 404


@pytest.mark.asyncio(loop_scope="session")
async def test_delete_post_removes_only_target(fastapi_client):
    campaign = await create_campaign_for_posts(fastapi_client)
    campaign_id = uuid.UUID(campaign["id"])
    target = await create_post(fastapi_client, campaign_id)
    other = await create_post(fastapi_client, campaign_id)

    response = await fastapi_client.delete(f"/api/v1/posts/{target['id']}")

    assert response.status_code == 204

    deleted = await fastapi_client.get(f"/api/v1/posts/{target['id']}")
    remaining = await fastapi_client.get(f"/api/v1/posts/{other['id']}")

    assert deleted.status_code == 404
    assert remaining.status_code == 200
    assert remaining.json() == other


@pytest.mark.asyncio(loop_scope="session")
async def test_delete_post_returns_404_when_missing(fastapi_client):
    response = await fastapi_client.delete(f"/api/v1/posts/{uuid.uuid4()}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Post not found"}


@pytest.mark.asyncio(loop_scope="session")
async def test_delete_post_rejects_invalid_id(fastapi_client):
    response = await fastapi_client.delete("/api/v1/posts/not-a-uuid")

    assert response.status_code == 422
