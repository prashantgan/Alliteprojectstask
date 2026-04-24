from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel


class MovieCreate(BaseModel):
    title: str


class MovieUpdate(BaseModel):
    title: Optional[str] = None
    year: Optional[str] = None
    genre: Optional[str] = None
    director: Optional[str] = None
    plot: Optional[str] = None
    poster: Optional[str] = None
    rated: Optional[str] = None
    runtime: Optional[str] = None
    language: Optional[str] = None
    country: Optional[str] = None


class MovieResponse(BaseModel):
    id: int
    title: str
    year: Optional[str] = None
    genre: Optional[str] = None
    director: Optional[str] = None
    plot: Optional[str] = None
    poster: Optional[str] = None
    imdb_id: Optional[str] = None
    rated: Optional[str] = None
    runtime: Optional[str] = None
    language: Optional[str] = None
    country: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CommentCreate(BaseModel):
    movie_id: int
    content: str
    author: Optional[str] = None


class CommentUpdate(BaseModel):
    content: Optional[str] = None
    author: Optional[str] = None


class CommentResponse(BaseModel):
    id: int
    movie_id: int
    content: str
    author: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
