import asyncio

import pytest

from .util import CAMPAIGN_RESPONSE_FIELDS, create_campaign


async def _seed(fastapi_client, count: int) -> list[dict]:
    campaigns = []
    for index in range(count):
        campaigns.append(
            await create_campaign(fastapi_client, name=f"Campaign {index}")
        )
        await asyncio.sleep(0.001)
    return campaigns


@pytest.mark.asyncio(loop_scope="session")
async def test_list_campaigns_returns_paginated_response(fastapi_client):
    response = await fastapi_client.get("/api/v1/campaigns/")

    assert response.status_code == 200
    assert response.json() == {
        "page": 1,
        "size": 50,
        "data": [],
        "has_next": False,
    }


@pytest.mark.asyncio(loop_scope="session")
async def test_list_campaigns_returns_campaigns(fastapi_client):
    created = await _seed(fastapi_client, 3)

    response = await fastapi_client.get("/api/v1/campaigns/")

    assert response.status_code == 200
    body = response.json()
    assert body["page"] == 1
    assert body["size"] == 50
    assert body["has_next"] is False
    assert len(body["data"]) == 3
    assert [campaign["id"] for campaign in body["data"]] == [
        campaign["id"] for campaign in reversed(created)
    ]
    assert set(body["data"][0]) == CAMPAIGN_RESPONSE_FIELDS


@pytest.mark.asyncio(loop_scope="session")
async def test_list_campaigns_paginates(fastapi_client):
    created = await _seed(fastapi_client, 3)
    expected_ids = {campaign["id"] for campaign in created}

    first = await fastapi_client.get(
        "/api/v1/campaigns/", params={"page": 1, "size": 2}
    )
    second = await fastapi_client.get(
        "/api/v1/campaigns/", params={"page": 2, "size": 2}
    )

    assert first.status_code == 200
    assert second.status_code == 200
    first_body = first.json()
    second_body = second.json()

    assert len(first_body["data"]) == 2
    assert first_body["has_next"] is True
    assert len(second_body["data"]) == 1
    assert second_body["has_next"] is False

    first_ids = {campaign["id"] for campaign in first_body["data"]}
    second_ids = {campaign["id"] for campaign in second_body["data"]}
    assert first_ids | second_ids == expected_ids
    assert first_ids.isdisjoint(second_ids)


@pytest.mark.asyncio(loop_scope="session")
async def test_list_campaigns_returns_empty_page_past_the_end(fastapi_client):
    await _seed(fastapi_client, 2)

    response = await fastapi_client.get(
        "/api/v1/campaigns/", params={"page": 5, "size": 10}
    )

    assert response.status_code == 200
    assert response.json()["data"] == []
    assert response.json()["has_next"] is False


@pytest.mark.asyncio(loop_scope="session")
async def test_list_campaigns_filters_by_name_case_insensitively(fastapi_client):
    launch = await create_campaign(fastapi_client, name="Summer Launch")
    await asyncio.sleep(0.001)
    await create_campaign(fastapi_client, name="Winter Sale")
    await asyncio.sleep(0.001)
    recap = await create_campaign(fastapi_client, name="summer recap")

    response = await fastapi_client.get(
        "/api/v1/campaigns/", params={"name": "SUMMER"}
    )

    assert response.status_code == 200
    assert [campaign["id"] for campaign in response.json()["data"]] == [
        recap["id"],
        launch["id"],
    ]


@pytest.mark.asyncio(loop_scope="session")
async def test_list_campaigns_treats_like_wildcards_as_literals(fastapi_client):
    literal = await create_campaign(fastapi_client, name="100% organic")
    await create_campaign(fastapi_client, name="100x organic")

    response = await fastapi_client.get(
        "/api/v1/campaigns/", params={"name": "%"}
    )

    assert response.status_code == 200
    assert [campaign["id"] for campaign in response.json()["data"]] == [
        literal["id"]
    ]


@pytest.mark.asyncio(loop_scope="session")
async def test_list_campaigns_sorts_by_created_at_ascending(fastapi_client):
    created = await _seed(fastapi_client, 3)

    response = await fastapi_client.get(
        "/api/v1/campaigns/",
        params={"sort_by": "created_at", "sort_order": "asc"},
    )

    assert response.status_code == 200
    assert [campaign["id"] for campaign in response.json()["data"]] == [
        campaign["id"] for campaign in created
    ]


@pytest.mark.asyncio(loop_scope="session")
async def test_list_campaigns_sorts_by_created_at_descending(fastapi_client):
    created = await _seed(fastapi_client, 3)

    response = await fastapi_client.get(
        "/api/v1/campaigns/",
        params={"sort_by": "created_at", "sort_order": "desc"},
    )

    assert response.status_code == 200
    assert [campaign["id"] for campaign in response.json()["data"]] == [
        campaign["id"] for campaign in reversed(created)
    ]


@pytest.mark.asyncio(loop_scope="session")
async def test_list_campaigns_sorts_by_updated_at(fastapi_client):
    created = await _seed(fastapi_client, 3)
    oldest = created[0]

    await fastapi_client.patch(
        f"/api/v1/campaigns/{oldest['id']}",
        json={"description": "updated"},
    )

    descending = await fastapi_client.get(
        "/api/v1/campaigns/",
        params={"sort_by": "updated_at", "sort_order": "desc"},
    )
    ascending = await fastapi_client.get(
        "/api/v1/campaigns/",
        params={"sort_by": "updated_at", "sort_order": "asc"},
    )

    assert descending.status_code == 200
    assert [campaign["id"] for campaign in descending.json()["data"]] == [
        oldest["id"],
        created[2]["id"],
        created[1]["id"],
    ]
    assert ascending.status_code == 200
    assert [campaign["id"] for campaign in ascending.json()["data"]] == [
        created[1]["id"],
        created[2]["id"],
        oldest["id"],
    ]


@pytest.mark.asyncio(loop_scope="session")
async def test_list_campaigns_rejects_invalid_sort_field(fastapi_client):
    response = await fastapi_client.get(
        "/api/v1/campaigns/", params={"sort_by": "name"}
    )

    assert response.status_code == 422


@pytest.mark.asyncio(loop_scope="session")
async def test_list_campaigns_rejects_invalid_sort_order(fastapi_client):
    response = await fastapi_client.get(
        "/api/v1/campaigns/", params={"sort_order": "sideways"}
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
async def test_list_campaigns_rejects_invalid_pagination(fastapi_client, params):
    response = await fastapi_client.get("/api/v1/campaigns/", params=params)

    assert response.status_code == 422
