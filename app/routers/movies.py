import os
from typing import List, Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Movie
from app.schemas import MovieCreate, MovieResponse, MovieUpdate

router = APIRouter(tags=["movies"])

OMDB_API_KEY = os.getenv("OMDB_API_KEY", "")


@router.post("/movies", response_model=MovieResponse, status_code=201)
async def create_movie(movie_data: MovieCreate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Movie).where(Movie.title.ilike(movie_data.title)))
    if result.scalars().first():
        raise HTTPException(status_code=409, detail="Movie already exists in database")

    async with httpx.AsyncClient() as client:
        response = await client.get(
            "http://www.omdbapi.com/",
            params={"apikey": OMDB_API_KEY, "t": movie_data.title}
        )

    data = response.json()

    if data.get("Response") == "False":
        raise HTTPException(status_code=404, detail=data.get("Error", "Movie not found in OMDB"))

    new_movie = Movie(
        title=data.get("Title", movie_data.title),
        year=data.get("Year"),
        genre=data.get("Genre"),
        director=data.get("Director"),
        plot=data.get("Plot"),
        poster=data.get("Poster"),
        imdb_id=data.get("imdbID"),
        rated=data.get("Rated"),
        runtime=data.get("Runtime"),
        language=data.get("Language"),
        country=data.get("Country"),
    )

    db.add(new_movie)
    await db.commit()
    await db.refresh(new_movie)
    return new_movie


@router.get("/movies", response_model=List[MovieResponse])
async def get_movies(
    title: Optional[str] = Query(None),
    genre: Optional[str] = Query(None),
    year: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    query = select(Movie)

    if title:
        query = query.where(Movie.title.ilike(f"%{title}%"))
    if genre:
        query = query.where(Movie.genre.ilike(f"%{genre}%"))
    if year:
        query = query.where(Movie.year == year)

    result = await db.execute(query)
    movies = result.scalars().all()
    return movies


@router.put("/movies/{movie_id}", response_model=MovieResponse)
async def update_movie(movie_id: int, movie_data: MovieUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Movie).where(Movie.id == movie_id))
    movie = result.scalars().first()

    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")

    if movie_data.title is not None:
        movie.title = movie_data.title
    if movie_data.year is not None:
        movie.year = movie_data.year
    if movie_data.genre is not None:
        movie.genre = movie_data.genre
    if movie_data.director is not None:
        movie.director = movie_data.director
    if movie_data.plot is not None:
        movie.plot = movie_data.plot
    if movie_data.poster is not None:
        movie.poster = movie_data.poster
    if movie_data.rated is not None:
        movie.rated = movie_data.rated
    if movie_data.runtime is not None:
        movie.runtime = movie_data.runtime
    if movie_data.language is not None:
        movie.language = movie_data.language
    if movie_data.country is not None:
        movie.country = movie_data.country

    await db.commit()
    await db.refresh(movie)
    return movie


@router.delete("/movies/{movie_id}")
async def delete_movie(movie_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Movie).where(Movie.id == movie_id))
    movie = result.scalars().first()

    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")

    await db.delete(movie)
    await db.commit()
    return {"message": "Movie deleted successfully"}
