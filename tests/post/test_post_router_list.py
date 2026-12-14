import uuid

import pytest

from .util import (
    POST_RESPONSE_FIELDS,
    create_campaign_for_posts,
    create_post,
    make_uploaded_at,
)


async def _seed(fastapi_client, campaign_id: uuid.UUID, count: int, **overrides):
    posts = []
    for index in range(count):
        post = await create_post(fastapi_client, campaign_id, **overrides)
        uploaded_at = make_uploaded_at(
            days_ago=count - index
        ).isoformat()
        response = await fastapi_client.patch(
            f"/api/v1/posts/{post['id']}",
            json={"uploaded_at": uploaded_at},
        )
        assert response.status_code == 200, response.text
        posts.append(response.json())
    return posts


@pytest.mark.asyncio(loop_scope="session")
async def test_list_posts_returns_paginated_response(fastapi_client):
    response = await fastapi_client.get("/api/v1/posts/")

    assert response.status_code == 200
    assert response.json() == {
        "page": 1,
        "size": 50,
        "data": [],
        "has_next": False,
    }


@pytest.mark.asyncio(loop_scope="session")
async def test_list_posts_returns_posts_newest_uploaded_first(fastapi_client):
    campaign = await create_campaign_for_posts(fastapi_client)
    created = await _seed(fastapi_client, uuid.UUID(campaign["id"]), 3)

    response = await fastapi_client.get("/api/v1/posts/")

    assert response.status_code == 200
    body = response.json()
    assert body["page"] == 1
    assert body["size"] == 50
    assert body["has_next"] is False
    assert [post["id"] for post in body["data"]] == [
        post["id"] for post in reversed(created)
    ]
    assert set(body["data"][0]) == POST_RESPONSE_FIELDS


@pytest.mark.asyncio(loop_scope="session")
async def test_list_posts_paginates(fastapi_client):
    campaign = await create_campaign_for_posts(fastapi_client)
    created = await _seed(fastapi_client, uuid.UUID(campaign["id"]), 3)
    expected_ids = {post["id"] for post in created}

    first = await fastapi_client.get(
        "/api/v1/posts/", params={"page": 1, "size": 2}
    )
    second = await fastapi_client.get(
        "/api/v1/posts/", params={"page": 2, "size": 2}
    )

    assert first.status_code == 200
    assert second.status_code == 200
    first_body = first.json()
    second_body = second.json()

    assert len(first_body["data"]) == 2
    assert first_body["has_next"] is True
    assert len(second_body["data"]) == 1
    assert second_body["has_next"] is False

    first_ids = {post["id"] for post in first_body["data"]}
    second_ids = {post["id"] for post in second_body["data"]}
    assert first_ids | second_ids == expected_ids
    assert first_ids.isdisjoint(second_ids)


@pytest.mark.asyncio(loop_scope="session")
async def test_list_posts_filters_by_campaign(fastapi_client):
    first_campaign = await create_campaign_for_posts(fastapi_client)
    second_campaign = await create_campaign_for_posts(fastapi_client)
    first_posts = await _seed(
        fastapi_client, uuid.UUID(first_campaign["id"]), 2
    )
    await _seed(fastapi_client, uuid.UUID(second_campaign["id"]), 1)

    response = await fastapi_client.get(
        "/api/v1/posts/",
        params={"campaign_id": first_campaign["id"]},
    )

    assert response.status_code == 200
    assert {post["id"] for post in response.json()["data"]} == {
        post["id"] for post in first_posts
    }


@pytest.mark.asyncio(loop_scope="session")
async def test_list_posts_filters_by_platform(fastapi_client):
    campaign = await create_campaign_for_posts(fastapi_client)
    campaign_id = uuid.UUID(campaign["id"])
    tiktok_posts = await _seed(fastapi_client, campaign_id, 2)

    response = await fastapi_client.get(
        "/api/v1/posts/", params={"platform": "tiktok"}
    )

    assert response.status_code == 200
    assert {post["id"] for post in response.json()["data"]} == {
        post["id"] for post in tiktok_posts
    }

    response = await fastapi_client.get(
        "/api/v1/posts/", params={"platform": "instagram"}
    )

    assert response.status_code == 200
    assert response.json()["data"] == []


@pytest.mark.asyncio(loop_scope="session")
async def test_list_posts_sorts_by_uploaded_at_ascending(fastapi_client):
    campaign = await create_campaign_for_posts(fastapi_client)
    created = await _seed(fastapi_client, uuid.UUID(campaign["id"]), 3)

    response = await fastapi_client.get(
        "/api/v1/posts/",
        params={"sort_by": "uploaded_at", "sort_order": "asc"},
    )

    assert response.status_code == 200
    assert [post["id"] for post in response.json()["data"]] == [
        post["id"] for post in created
    ]


@pytest.mark.asyncio(loop_scope="session")
async def test_list_posts_sorts_by_created_at(fastapi_client):
    campaign = await create_campaign_for_posts(fastapi_client)
    created = await _seed(fastapi_client, uuid.UUID(campaign["id"]), 3)

    response = await fastapi_client.get(
        "/api/v1/posts/",
        params={"sort_by": "created_at", "sort_order": "asc"},
    )

    assert response.status_code == 200
    assert [post["id"] for post in response.json()["data"]] == [
        post["id"] for post in created
    ]


@pytest.mark.asyncio(loop_scope="session")
async def test_list_posts_sorts_by_updated_at(fastapi_client):
    campaign = await create_campaign_for_posts(fastapi_client)
    created = await _seed(fastapi_client, uuid.UUID(campaign["id"]), 3)
    oldest = created[0]

    await fastapi_client.patch(
        f"/api/v1/posts/{oldest['id']}",
        json={"url": "https://www.tiktok.com/@creator/video/1000000007"},
    )

    response = await fastapi_client.get(
        "/api/v1/posts/",
        params={"sort_by": "updated_at", "sort_order": "desc"},
    )

    assert response.status_code == 200
    assert [post["id"] for post in response.json()["data"]] == [
        oldest["id"],
        created[2]["id"],
        created[1]["id"],
    ]


@pytest.mark.asyncio(loop_scope="session")
async def test_list_posts_rejects_invalid_campaign_id(fastapi_client):
    response = await fastapi_client.get(
        "/api/v1/posts/", params={"campaign_id": "not-a-uuid"}
    )

    assert response.status_code == 422


@pytest.mark.asyncio(loop_scope="session")
async def test_list_posts_rejects_invalid_platform(fastapi_client):
    response = await fastapi_client.get(
        "/api/v1/posts/", params={"platform": "myspace"}
    )

    assert response.status_code == 422


@pytest.mark.asyncio(loop_scope="session")
async def test_list_posts_rejects_invalid_sort_field(fastapi_client):
    response = await fastapi_client.get(
        "/api/v1/posts/", params={"sort_by": "url"}
    )

    assert response.status_code == 422


@pytest.mark.asyncio(loop_scope="session")
async def test_list_posts_rejects_invalid_sort_order(fastapi_client):
    response = await fastapi_client.get(
        "/api/v1/posts/", params={"sort_order": "sideways"}
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "params",
    [
        {"page": 0},
        {"size": 0},
        {"size": 101},
    ],
)
@pytest.mark.asyncio(loop_scope="session")
async def test_list_posts_rejects_invalid_pagination(fastapi_client, params):
    response = await fastapi_client.get("/api/v1/posts/", params=params)

    assert response.status_code == 422
