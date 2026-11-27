"""Permission helpers: who may see or change what.

Non-members get 404 (not 403) so the API does not reveal which projects exist.
"""
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import ProjectMember, Task, User


def require_member(db: Session, project_id: int, user: User) -> ProjectMember:
    membership = db.get(ProjectMember, (project_id, user.id))
    if membership is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return membership


def require_owner(db: Session, project_id: int, user: User) -> ProjectMember:
    membership = require_member(db, project_id, user)
    if membership.role != "owner":
        raise HTTPException(status_code=403, detail="Only the project owner can do this")
    return membership


def get_task_for_member(db: Session, task_id: int, user: User) -> Task:
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    try:
        require_member(db, task.project_id, user)
    except HTTPException:
        raise HTTPException(status_code=404, detail="Task not found")
    return task
