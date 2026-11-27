from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Comment, User
from app.schemas import CommentCreate, CommentOut
from app.services.access import get_task_for_member

router = APIRouter(prefix="/api/tasks", tags=["comments"])


@router.post("/{task_id}/comments", response_model=CommentOut, status_code=201)
def add_comment(task_id: int, payload: CommentCreate, db: Session = Depends(get_db),
                user: User = Depends(get_current_user)):
    task = get_task_for_member(db, task_id, user)
    comment = Comment(task_id=task.id, author_id=user.id, body=payload.body)
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return CommentOut(
        id=comment.id, task_id=comment.task_id, author_id=user.id,
        author_username=user.username, body=comment.body, created_at=comment.created_at,
    )


@router.get("/{task_id}/comments", response_model=list[CommentOut])
def list_comments(task_id: int, db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    task = get_task_for_member(db, task_id, user)
    rows = db.execute(
        select(Comment, User)
        .join(User, User.id == Comment.author_id)
        .where(Comment.task_id == task.id)
        .order_by(Comment.id)
    ).all()
    return [
        CommentOut(
            id=c.id, task_id=c.task_id, author_id=u.id,
            author_username=u.username, body=c.body, created_at=c.created_at,
        )
        for c, u in rows
    ]
