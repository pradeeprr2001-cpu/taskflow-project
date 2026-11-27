from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import ProjectMember, Task, User
from app.schemas import Priority, Status, TaskCreate, TaskOut, TaskUpdate
from app.services.access import get_task_for_member, require_member

router = APIRouter(prefix="/api", tags=["tasks"])

NOT_NULLABLE = ("title", "status", "priority")


def ensure_assignee_is_member(db: Session, project_id: int, assignee_id: int) -> None:
    if db.get(ProjectMember, (project_id, assignee_id)) is None:
        raise HTTPException(status_code=400, detail="Assignee must be a member of the project")


@router.post("/projects/{project_id}/tasks", response_model=TaskOut, status_code=201)
def create_task(project_id: int, payload: TaskCreate, db: Session = Depends(get_db),
                user: User = Depends(get_current_user)):
    require_member(db, project_id, user)
    if payload.assignee_id is not None:
        ensure_assignee_is_member(db, project_id, payload.assignee_id)

    task = Task(**payload.model_dump(), project_id=project_id, created_by_id=user.id)
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get("/projects/{project_id}/tasks", response_model=list[TaskOut])
def list_tasks(
    project_id: int,
    task_status: Status | None = Query(default=None, alias="status"),
    priority: Priority | None = None,
    assignee_id: int | None = None,
    overdue: bool = False,
    search: str | None = Query(default=None, max_length=100),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    require_member(db, project_id, user)

    stmt = select(Task).where(Task.project_id == project_id)
    if task_status:
        stmt = stmt.where(Task.status == task_status)
    if priority:
        stmt = stmt.where(Task.priority == priority)
    if assignee_id is not None:
        stmt = stmt.where(Task.assignee_id == assignee_id)
    if overdue:
        stmt = stmt.where(
            Task.status != "done", Task.due_date.is_not(None), Task.due_date < date.today()
        )
    if search:
        stmt = stmt.where(Task.title.ilike(f"%{search}%"))

    stmt = stmt.order_by(Task.id.desc()).offset(skip).limit(limit)
    return db.scalars(stmt).all()


@router.get("/tasks/{task_id}", response_model=TaskOut)
def get_task(task_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return get_task_for_member(db, task_id, user)


@router.patch("/tasks/{task_id}", response_model=TaskOut)
def update_task(task_id: int, payload: TaskUpdate, db: Session = Depends(get_db),
                user: User = Depends(get_current_user)):
    task = get_task_for_member(db, task_id, user)
    data = payload.model_dump(exclude_unset=True)

    for field in NOT_NULLABLE:
        if field in data and data[field] is None:
            raise HTTPException(status_code=422, detail=f"{field} cannot be null")
    if data.get("assignee_id") is not None:
        ensure_assignee_is_member(db, task.project_id, data["assignee_id"])

    for field, value in data.items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


@router.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    task = get_task_for_member(db, task_id, user)
    db.delete(task)
    db.commit()
    return Response(status_code=204)
