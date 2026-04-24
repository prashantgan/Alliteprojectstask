from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


def make_mock_httpx(omdb_data: dict):
    mock_response = MagicMock()
    mock_response.json.return_value = omdb_data

    mock_client = MagicMock()
    mock_client.get = AsyncMock(return_value=mock_response)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)

    return MagicMock(return_value=mock_client)


async def _create_movie(client: AsyncClient, omdb_data: dict, title: str = "Inception") -> int:
    data = {**omdb_data, "Title": title}
    with patch("app.routers.movies.httpx.AsyncClient", make_mock_httpx(data)):
        resp = await client.post("/movies", json={"title": title})
    return resp.json()["id"]


async def test_create_comment_success(client: AsyncClient, omdb_response_data: dict):
    movie_id = await _create_movie(client, omdb_response_data)

    response = await client.post(
        "/comments",
        json={"movie_id": movie_id, "content": "Amazing movie!", "author": "Alice"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["content"] == "Amazing movie!"
    assert data["author"] == "Alice"
    assert data["movie_id"] == movie_id


async def test_create_comment_no_author(client: AsyncClient, omdb_response_data: dict):
    movie_id = await _create_movie(client, omdb_response_data)

    response = await client.post("/comments", json={"movie_id": movie_id, "content": "Great film!"})
    assert response.status_code == 201
    assert response.json()["author"] is None


async def test_create_comment_movie_not_found(client: AsyncClient):
    response = await client.post("/comments", json={"movie_id": 9999, "content": "Hello"})
    assert response.status_code == 404


async def test_get_comments_empty(client: AsyncClient):
    response = await client.get("/comments")
    assert response.status_code == 200
    assert response.json() == []


async def test_get_comments_all(client: AsyncClient, omdb_response_data: dict):
    movie_id_1 = await _create_movie(client, omdb_response_data, title="Inception")
    movie_id_2 = await _create_movie(
        client, {**omdb_response_data, "imdbID": "tt0816692"}, title="Interstellar"
    )

    await client.post("/comments", json={"movie_id": movie_id_1, "content": "Great!"})
    await client.post("/comments", json={"movie_id": movie_id_2, "content": "Loved it!"})

    response = await client.get("/comments")
    assert response.status_code == 200
    assert len(response.json()) == 2


async def test_get_comments_filter_by_movie_id(client: AsyncClient, omdb_response_data: dict):
    movie_id_1 = await _create_movie(client, omdb_response_data, title="Inception")
    movie_id_2 = await _create_movie(
        client, {**omdb_response_data, "imdbID": "tt0816692"}, title="Interstellar"
    )

    await client.post("/comments", json={"movie_id": movie_id_1, "content": "Comment 1"})
    await client.post("/comments", json={"movie_id": movie_id_2, "content": "Comment 2"})

    response = await client.get("/comments", params={"movie_id": movie_id_1})
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["movie_id"] == movie_id_1


async def test_update_comment_success(client: AsyncClient, omdb_response_data: dict):
    movie_id = await _create_movie(client, omdb_response_data)

    create_resp = await client.post(
        "/comments",
        json={"movie_id": movie_id, "content": "Original", "author": "Bob"},
    )
    comment_id = create_resp.json()["id"]

    response = await client.put(f"/comments/{comment_id}", json={"content": "Updated content"})
    assert response.status_code == 200
    assert response.json()["content"] == "Updated content"
    assert response.json()["author"] == "Bob"


async def test_update_comment_not_found(client: AsyncClient):
    response = await client.put("/comments/9999", json={"content": "Updated"})
    assert response.status_code == 404


async def test_delete_comment_success(client: AsyncClient, omdb_response_data: dict):
    movie_id = await _create_movie(client, omdb_response_data)

    create_resp = await client.post("/comments", json={"movie_id": movie_id, "content": "Delete me"})
    comment_id = create_resp.json()["id"]

    response = await client.delete(f"/comments/{comment_id}")
    assert response.status_code == 200
    assert response.json()["message"] == "Comment deleted successfully"


async def test_delete_comment_not_found(client: AsyncClient):
    response = await client.delete("/comments/9999")
    assert response.status_code == 404
