"""
Code Review & Collaboration Platform
--------------------------------------
A REST API for code reviews, issue tracking, and team discussions,
built with FastAPI and SQLAlchemy.

Run with:
    uvicorn app.main:app --reload

Then open http://127.0.0.1:8000/docs for interactive API docs.
"""

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import models
from .database import Base, engine
from .routers import auth, discussions, issues, projects, reviews, users

# Create all database tables on startup (for demo/dev purposes).
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Code Review & Collaboration Platform",
    description=(
        "A platform for code reviews, issue tracking, and team discussions, "
        "with role-based access control (owner / maintainer / developer / viewer)."
    ),
    version="1.0.0",
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(projects.router)
app.include_router(reviews.router)
app.include_router(issues.router)
app.include_router(discussions.router)

# Serve the frontend's CSS/JS assets.
app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.get("/", tags=["Frontend"])
def serve_frontend():
    """Serve the single-page frontend application."""
    return FileResponse("app/static/index.html")


@app.get("/api", tags=["Health"])
def api_status():
    return {"status": "ok", "message": "Code Review & Collaboration Platform API"}
