"""
Issue tracking routes: create, list, and update issues within a project.
"""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..dependencies import get_project_or_404, require_project_member

router = APIRouter(prefix="/projects/{project_id}/issues", tags=["Issues"])


def _get_issue_or_404(db: Session, project_id: int, issue_id: int) -> models.Issue:
    issue = (
        db.query(models.Issue)
        .filter(models.Issue.id == issue_id, models.Issue.project_id == project_id)
        .first()
    )
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    return issue


@router.post("/", response_model=schemas.IssueOut, status_code=status.HTTP_201_CREATED)
def create_issue(
    project_id: int,
    issue_in: schemas.IssueCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_project_member),
):
    get_project_or_404(project_id, db)
    issue = models.Issue(
        project_id=project_id,
        reporter_id=current_user.id,
        assignee_id=issue_in.assignee_id,
        title=issue_in.title,
        description=issue_in.description,
        priority=issue_in.priority,
    )
    db.add(issue)
    db.commit()
    db.refresh(issue)
    return issue


@router.get("/", response_model=List[schemas.IssueOut])
def list_issues(project_id: int, db: Session = Depends(get_db)):
    get_project_or_404(project_id, db)
    return db.query(models.Issue).filter(models.Issue.project_id == project_id).all()


@router.get("/{issue_id}", response_model=schemas.IssueOut)
def get_issue(project_id: int, issue_id: int, db: Session = Depends(get_db)):
    return _get_issue_or_404(db, project_id, issue_id)


@router.patch("/{issue_id}", response_model=schemas.IssueOut)
def update_issue(
    project_id: int,
    issue_id: int,
    update: schemas.IssueUpdate,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_project_member),
):
    issue = _get_issue_or_404(db, project_id, issue_id)
    for field, value in update.model_dump(exclude_unset=True).items():
        setattr(issue, field, value)
    db.commit()
    db.refresh(issue)
    return issue
