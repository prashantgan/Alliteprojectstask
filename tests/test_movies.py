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

    mock_httpx = MagicMock(return_value=mock_client)
    return mock_httpx


async def test_create_movie_success(client: AsyncClient, omdb_response_data: dict):
    with patch("app.routers.movies.httpx.AsyncClient", make_mock_httpx(omdb_response_data)):
        response = await client.post("/movies", json={"title": "Inception"})

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Inception"
    assert data["year"] == "2010"
    assert data["director"] == "Christopher Nolan"
    assert data["imdb_id"] == "tt1375666"
    assert "id" in data


async def test_create_movie_duplicate(client: AsyncClient, omdb_response_data: dict):
    with patch("app.routers.movies.httpx.AsyncClient", make_mock_httpx(omdb_response_data)):
        await client.post("/movies", json={"title": "Inception"})
        response = await client.post("/movies", json={"title": "Inception"})

    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


async def test_create_movie_not_found_in_omdb(client: AsyncClient):
    omdb_not_found = {"Response": "False", "Error": "Movie not found!"}
    with patch("app.routers.movies.httpx.AsyncClient", make_mock_httpx(omdb_not_found)):
        response = await client.post("/movies", json={"title": "NotARealMovie12345"})

    assert response.status_code == 404
    assert "Movie not found!" in response.json()["detail"]


async def test_get_movies_empty(client: AsyncClient):
    response = await client.get("/movies")
    assert response.status_code == 200
    assert response.json() == []


async def test_get_movies_returns_all(client: AsyncClient, omdb_response_data: dict):
    with patch("app.routers.movies.httpx.AsyncClient", make_mock_httpx(omdb_response_data)):
        await client.post("/movies", json={"title": "Inception"})

    interstellar_data = {**omdb_response_data, "Title": "Interstellar", "imdbID": "tt0816692"}
    with patch("app.routers.movies.httpx.AsyncClient", make_mock_httpx(interstellar_data)):
        await client.post("/movies", json={"title": "Interstellar"})

    response = await client.get("/movies")
    assert response.status_code == 200
    assert len(response.json()) == 2


async def test_get_movies_filter_by_title(client: AsyncClient, omdb_response_data: dict):
    with patch("app.routers.movies.httpx.AsyncClient", make_mock_httpx(omdb_response_data)):
        await client.post("/movies", json={"title": "Inception"})

    interstellar_data = {**omdb_response_data, "Title": "Interstellar", "imdbID": "tt0816692"}
    with patch("app.routers.movies.httpx.AsyncClient", make_mock_httpx(interstellar_data)):
        await client.post("/movies", json={"title": "Interstellar"})

    response = await client.get("/movies", params={"title": "Inter"})
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["title"] == "Interstellar"


async def test_get_movies_filter_by_genre(client: AsyncClient, omdb_response_data: dict):
    with patch("app.routers.movies.httpx.AsyncClient", make_mock_httpx(omdb_response_data)):
        await client.post("/movies", json={"title": "Inception"})

    response = await client.get("/movies", params={"genre": "Sci-Fi"})
    assert response.status_code == 200
    assert len(response.json()) == 1


async def test_get_movies_filter_by_year(client: AsyncClient, omdb_response_data: dict):
    with patch("app.routers.movies.httpx.AsyncClient", make_mock_httpx(omdb_response_data)):
        await client.post("/movies", json={"title": "Inception"})

    interstellar_data = {**omdb_response_data, "Title": "Interstellar", "Year": "2014", "imdbID": "tt0816692"}
    with patch("app.routers.movies.httpx.AsyncClient", make_mock_httpx(interstellar_data)):
        await client.post("/movies", json={"title": "Interstellar"})

    response = await client.get("/movies", params={"year": "2010"})
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["year"] == "2010"


async def test_update_movie_success(client: AsyncClient, omdb_response_data: dict):
    with patch("app.routers.movies.httpx.AsyncClient", make_mock_httpx(omdb_response_data)):
        create_resp = await client.post("/movies", json={"title": "Inception"})

    movie_id = create_resp.json()["id"]
    response = await client.put(f"/movies/{movie_id}", json={"plot": "Updated plot"})
    assert response.status_code == 200
    assert response.json()["plot"] == "Updated plot"
    assert response.json()["title"] == "Inception"


async def test_update_movie_not_found(client: AsyncClient):
    response = await client.put("/movies/9999", json={"plot": "Something"})
    assert response.status_code == 404


async def test_delete_movie_success(client: AsyncClient, omdb_response_data: dict):
    with patch("app.routers.movies.httpx.AsyncClient", make_mock_httpx(omdb_response_data)):
        create_resp = await client.post("/movies", json={"title": "Inception"})

    movie_id = create_resp.json()["id"]
    response = await client.delete(f"/movies/{movie_id}")
    assert response.status_code == 200
    assert response.json()["message"] == "Movie deleted successfully"

    get_resp = await client.get("/movies", params={"title": "Inception"})
    assert len(get_resp.json()) == 0


async def test_delete_movie_cascades_comments(client: AsyncClient, omdb_response_data: dict):
    with patch("app.routers.movies.httpx.AsyncClient", make_mock_httpx(omdb_response_data)):
        create_resp = await client.post("/movies", json={"title": "Inception"})

    movie_id = create_resp.json()["id"]
    await client.post("/comments", json={"movie_id": movie_id, "content": "Great!"})
    await client.post("/comments", json={"movie_id": movie_id, "content": "Loved it!"})

    await client.delete(f"/movies/{movie_id}")

    comments_resp = await client.get("/comments", params={"movie_id": movie_id})
    assert len(comments_resp.json()) == 0


async def test_delete_movie_not_found(client: AsyncClient):
    response = await client.delete("/movies/9999")
    assert response.status_code == 404
