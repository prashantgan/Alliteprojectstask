from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Comment, Movie
from app.schemas import CommentCreate, CommentResponse, CommentUpdate

router = APIRouter(tags=["comments"])


@router.post("/comments", response_model=CommentResponse, status_code=201)
async def create_comment(comment_data: CommentCreate, db: AsyncSession = Depends(get_db)):
    movie_result = await db.execute(select(Movie).where(Movie.id == comment_data.movie_id))
    if not movie_result.scalars().first():
        raise HTTPException(status_code=404, detail="Movie not found")

    new_comment = Comment(
        movie_id=comment_data.movie_id,
        content=comment_data.content,
        author=comment_data.author,
    )

    db.add(new_comment)
    await db.commit()
    await db.refresh(new_comment)
    return new_comment


@router.get("/comments", response_model=List[CommentResponse])
async def get_comments(
    movie_id: Optional[int] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    query = select(Comment)
    if movie_id is not None:
        query = query.where(Comment.movie_id == movie_id)

    result = await db.execute(query)
    comments = result.scalars().all()
    return comments


@router.put("/comments/{comment_id}", response_model=CommentResponse)
async def update_comment(comment_id: int, comment_data: CommentUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Comment).where(Comment.id == comment_id))
    comment = result.scalars().first()

    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")

    if comment_data.content is not None:
        comment.content = comment_data.content
    if comment_data.author is not None:
        comment.author = comment_data.author

    await db.commit()
    await db.refresh(comment)
    return comment


@router.delete("/comments/{comment_id}")
async def delete_comment(comment_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Comment).where(Comment.id == comment_id))
    comment = result.scalars().first()

    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")

    await db.delete(comment)
    await db.commit()
    return {"message": "Comment deleted successfully"}
