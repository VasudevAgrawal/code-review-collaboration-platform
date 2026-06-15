# Code Review & Collaboration Platform

A REST API for code reviews, issue tracking, and team discussions — built with
**FastAPI**, **SQLAlchemy**, and **JWT authentication**. The design follows
Object-Oriented principles (clear entity classes, a shared timestamp mixin,
separation between ORM models and API schemas) and implements
**role-based access control (RBAC)** to keep backend services secure and
maintainable.

## Features

- **Authentication** — JWT-based registration and login (`passlib` + `python-jose`)
- **Projects** — create projects and manage team membership
- **Role-Based Access Control** — per-project roles: `owner`, `maintainer`,
  `developer`, `viewer` (plus a global `admin` role)
  - Only owners/maintainers can approve or merge code reviews
  - Only project members can create reviews, issues, and discussions
  - Admins can manage users and bypass project-level checks
- **Code Reviews** — create reviews, comment on them, and transition status
  (`open` → `changes_requested` / `approved` → `merged` / `closed`)
- **Issue Tracking** — create, assign, prioritize, and update issues
- **Team Discussions** — create discussion threads and reply with comments

## Project Structure

```
code_review_platform/
├── app/
│   ├── main.py            # FastAPI app & router registration
│   ├── database.py         # SQLAlchemy engine/session setup
│   ├── models.py           # ORM models (User, Project, CodeReview, Issue, Discussion...)
│   ├── schemas.py           # Pydantic request/response schemas
│   ├── auth.py              # Password hashing & JWT helpers
│   ├── dependencies.py      # Auth & RBAC dependencies
│   └── routers/
│       ├── auth.py          # /auth/register, /auth/login
│       ├── users.py         # /users/me, /users (admin)
│       ├── projects.py      # /projects, /projects/{id}/members
│       ├── reviews.py       # /projects/{id}/reviews
│       ├── issues.py        # /projects/{id}/issues
│       └── discussions.py   # /projects/{id}/discussions
├── requirements.txt
└── README.md
```

## Setup & Run

```bash
# 1. Create a virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate        # on Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the development server
uvicorn app.main:app --reload
```

Open **http://127.0.0.1:8000/docs** for the interactive Swagger UI, where you
can register users, obtain a JWT token, and try every endpoint.

## Typical Workflow

1. `POST /auth/register` — register a user (the first user becomes an admin)
2. `POST /auth/login` — log in to receive a JWT access token
3. `POST /projects/` — create a project (you become its `owner`)
4. `POST /projects/{id}/members` — add teammates with a role
5. `POST /projects/{id}/reviews` — open a code review
6. `POST /projects/{id}/reviews/{review_id}/comments` — discuss the review
7. `PATCH /projects/{id}/reviews/{review_id}/status` — approve/merge (owner/maintainer only)
8. `POST /projects/{id}/issues` and `POST /projects/{id}/discussions` — track work and collaborate

## Notes

- Uses SQLite by default for simplicity (`code_review_platform.db`),
  but `database.py` can be pointed at PostgreSQL/MySQL by changing
  `SQLALCHEMY_DATABASE_URL`.
- `SECRET_KEY` in `auth.py` should be replaced with a secure, environment-based
  secret before any real deployment.
