# TaskFlow API

A team task-management backend (like a mini Trello/Jira) built with **FastAPI**, **SQLAlchemy 2.0**,
and **PostgreSQL** (SQLite works too for zero-setup local runs). Includes JWT auth, project
membership with roles, task filtering and pagination, comments, a dashboard summary, and a test suite.

## Features
- Register / login with JWT, bcrypt-hashed passwords
- **Projects** with members (many-to-many, role: `owner` or `member`)
- **Tasks** with status (`todo`, `in_progress`, `done`), priority, due date, assignee
- Filter tasks by status, priority, assignee, overdue, title search; pagination
- **Comments** on tasks
- **Dashboard** per project: tasks by status and overdue count
- Permissions: only members see a project; only the owner can add/remove members or delete the project
- Non-members get `404` instead of `403`, so project existence is not leaked
- 31 automated tests

## Quick start (Windows PowerShell, no Docker or PostgreSQL needed)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python demo.py                               # watch a full scenario run, step by step
python -m pytest -v                          # run the tests
python seed.py                               # optional: add demo data (alice / password123)
python -m uvicorn app.main:app --reload      # start the API, then open http://127.0.0.1:8000/docs
```
If activation is blocked, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first.

## Using PostgreSQL
1. Create an empty database called `taskflow` (pgAdmin, or `CREATE DATABASE taskflow;`).
2. Copy `.env.example` to `.env`, uncomment the PostgreSQL `DATABASE_URL` line and put in your password.
3. Start the API again. Tables are created automatically on startup.

## Trying it in Swagger (/docs)
1. `POST /api/auth/register` then click **Authorize** (top right) and log in with the same username and password.
2. `POST /api/projects` to create a project, then `POST /api/projects/{id}/tasks` to add tasks.
3. Register a second user, add them with `POST /api/projects/{id}/members`, and assign tasks to them.

## Endpoints
| Method | Path | Who | Description |
|---|---|---|---|
| POST | `/api/auth/register` | anyone | Create account |
| POST | `/api/auth/login` | anyone | Get JWT |
| GET | `/api/auth/me` | user | Current user |
| POST / GET | `/api/projects` | user | Create / list my projects |
| GET | `/api/projects/{id}` | member | Project details |
| DELETE | `/api/projects/{id}` | owner | Delete project and its tasks |
| GET | `/api/projects/{id}/summary` | member | Counts by status + overdue |
| GET / POST | `/api/projects/{id}/members` | member / owner | List / add member |
| DELETE | `/api/projects/{id}/members/{user_id}` | owner | Remove member |
| POST / GET | `/api/projects/{id}/tasks` | member | Create / list (filters, search, pagination) |
| GET / PATCH / DELETE | `/api/tasks/{id}` | member | Read / update / delete task |
| POST / GET | `/api/tasks/{id}/comments` | member | Add / list comments |

Task list filters: `status`, `priority`, `assignee_id`, `overdue=true`, `search`, `skip`, `limit`.

## Project layout
```
app/
  main.py          app setup, routers
  config.py        settings from environment / .env
  database.py      engine and session
  models.py        User, Project, ProjectMember, Task, Comment
  schemas.py       request/response validation (Pydantic)
  security.py      password hashing, JWT
  deps.py          current-user dependency
  services/access.py   permission checks (member / owner)
  routers/         auth, projects, tasks, comments
tests/             pytest suite (in-memory SQLite)
demo.py            scripted walkthrough
seed.py            demo data loader
```

## Design notes
- `ProjectMember` is an association table with a `role` column: a many-to-many relationship that carries data.
- Permission checks live in one place (`services/access.py`), not repeated in every route.
- `PATCH` uses `exclude_unset`, so omitted fields stay unchanged while `assignee_id: null` can unassign.
- Removing a member unassigns their tasks, so no task points at someone outside the project.
- Status and priority are validated with `Literal` types, keeping the database schema simple.

## Ideas to extend
- Alembic migrations, refresh tokens, task activity log, email notifications, Docker deployment
