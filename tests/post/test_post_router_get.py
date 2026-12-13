import uuid

import pytest

from .util import POST_RESPONSE_FIELDS, create_campaign_for_posts, create_post


@pytest.mark.asyncio(loop_scope="session")
async def test_get_post_returns_post(fastapi_client):
    campaign = await create_campaign_for_posts(fastapi_client)
    created = await create_post(fastapi_client, uuid.UUID(campaign["id"]))

    response = await fastapi_client.get(f"/api/v1/posts/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created
    assert set(response.json()) == POST_RESPONSE_FIELDS


@pytest.mark.asyncio(loop_scope="session")
async def test_get_post_returns_404_when_missing(fastapi_client):
    response = await fastapi_client.get(f"/api/v1/posts/{uuid.uuid4()}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Post not found"}


@pytest.mark.asyncio(loop_scope="session")
async def test_get_post_rejects_invalid_id(fastapi_client):
    response = await fastapi_client.get("/api/v1/posts/not-a-uuid")

    assert response.status_code == 422
