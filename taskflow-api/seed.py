"""Fill the database with demo data so you can explore /docs immediately.

Run:  python seed.py
Then log in at /docs with  alice / password123  (or bob / password123).
"""
from datetime import date, timedelta

from app.database import Base, SessionLocal, engine
from app.models import Comment, Project, ProjectMember, Task, User
from app.security import hash_password


def main() -> None:
    Base.metadata.create_all(engine)
    db = SessionLocal()
    try:
        if db.query(User).filter_by(username="alice").first():
            print("Demo data already exists. Log in with alice / password123")
            return

        alice = User(username="alice", password_hash=hash_password("password123"))
        bob = User(username="bob", password_hash=hash_password("password123"))
        db.add_all([alice, bob])
        db.flush()

        project = Project(name="Website Redesign", description="Q4 redesign", owner_id=alice.id)
        project.members.append(ProjectMember(user_id=alice.id, role="owner"))
        project.members.append(ProjectMember(user_id=bob.id, role="member"))
        db.add(project)
        db.flush()

        today = date.today()
        tasks = [
            Task(project_id=project.id, title="Design homepage", status="done", priority="high",
                 assignee_id=bob.id, created_by_id=alice.id, due_date=today - timedelta(days=3)),
            Task(project_id=project.id, title="Build login page", status="in_progress",
                 priority="high", assignee_id=bob.id, created_by_id=alice.id,
                 due_date=today + timedelta(days=2)),
            Task(project_id=project.id, title="Write API docs", status="todo", priority="medium",
                 assignee_id=alice.id, created_by_id=alice.id, due_date=today - timedelta(days=1)),
            Task(project_id=project.id, title="Set up CI", status="todo", priority="low",
                 created_by_id=alice.id),
        ]
        db.add_all(tasks)
        db.flush()
        db.add(Comment(task_id=tasks[1].id, author_id=bob.id, body="Started on the form layout."))
        db.commit()
        print("Done! Log in at http://127.0.0.1:8000/docs with alice / password123")
    finally:
        db.close()


if __name__ == "__main__":
    main()
