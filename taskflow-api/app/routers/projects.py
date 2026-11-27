from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Project, ProjectMember, Task, User
from app.schemas import MemberAdd, MemberOut, ProjectCreate, ProjectOut, ProjectSummary
from app.services.access import require_member, require_owner

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.post("", response_model=ProjectOut, status_code=201)
def create_project(payload: ProjectCreate, db: Session = Depends(get_db),
                   user: User = Depends(get_current_user)):
    project = Project(name=payload.name, description=payload.description, owner_id=user.id)
    project.members.append(ProjectMember(user_id=user.id, role="owner"))
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("", response_model=list[ProjectOut])
def list_my_projects(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    stmt = (
        select(Project)
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .where(ProjectMember.user_id == user.id)
        .order_by(Project.id)
    )
    return db.scalars(stmt).all()


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, db: Session = Depends(get_db),
                user: User = Depends(get_current_user)):
    require_member(db, project_id, user)
    return db.get(Project, project_id)


@router.delete("/{project_id}", status_code=204)
def delete_project(project_id: int, db: Session = Depends(get_db),
                   user: User = Depends(get_current_user)):
    require_owner(db, project_id, user)
    db.delete(db.get(Project, project_id))
    db.commit()
    return Response(status_code=204)


@router.get("/{project_id}/summary", response_model=ProjectSummary)
def project_summary(project_id: int, db: Session = Depends(get_db),
                    user: User = Depends(get_current_user)):
    require_member(db, project_id, user)

    rows = db.execute(
        select(Task.status, func.count(Task.id))
        .where(Task.project_id == project_id)
        .group_by(Task.status)
    ).all()
    by_status = {"todo": 0, "in_progress": 0, "done": 0}
    for task_status, count in rows:
        by_status[task_status] = count

    overdue = db.scalar(
        select(func.count(Task.id)).where(
            Task.project_id == project_id,
            Task.status != "done",
            Task.due_date.is_not(None),
            Task.due_date < date.today(),
        )
    ) or 0

    return ProjectSummary(
        project_id=project_id,
        total_tasks=sum(by_status.values()),
        by_status=by_status,
        overdue=overdue,
    )


# ---------- members ----------
@router.get("/{project_id}/members", response_model=list[MemberOut])
def list_members(project_id: int, db: Session = Depends(get_db),
                 user: User = Depends(get_current_user)):
    require_member(db, project_id, user)
    rows = db.execute(
        select(ProjectMember, User)
        .join(User, User.id == ProjectMember.user_id)
        .where(ProjectMember.project_id == project_id)
        .order_by(User.id)
    ).all()
    return [MemberOut(user_id=u.id, username=u.username, role=m.role) for m, u in rows]


@router.post("/{project_id}/members", response_model=MemberOut, status_code=201)
def add_member(project_id: int, payload: MemberAdd, db: Session = Depends(get_db),
               user: User = Depends(get_current_user)):
    require_owner(db, project_id, user)
    target = db.scalar(select(User).where(User.username == payload.username))
    if target is None:
        raise HTTPException(status_code=404, detail="User not found")
    if db.get(ProjectMember, (project_id, target.id)) is not None:
        raise HTTPException(status_code=409, detail="User is already a member")
    db.add(ProjectMember(project_id=project_id, user_id=target.id, role="member"))
    db.commit()
    return MemberOut(user_id=target.id, username=target.username, role="member")


@router.delete("/{project_id}/members/{member_id}", status_code=204)
def remove_member(project_id: int, member_id: int, db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    require_owner(db, project_id, user)
    member = db.get(ProjectMember, (project_id, member_id))
    if member is None:
        raise HTTPException(status_code=404, detail="Member not found")
    if member.role == "owner":
        raise HTTPException(status_code=400, detail="The project owner cannot be removed")
    # Their tasks become unassigned instead of pointing at a non-member.
    db.execute(
        update(Task)
        .where(Task.project_id == project_id, Task.assignee_id == member_id)
        .values(assignee_id=None)
    )
    db.delete(member)
    db.commit()
    return Response(status_code=204)
