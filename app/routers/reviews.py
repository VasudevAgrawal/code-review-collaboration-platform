"""
Code review routes: create reviews, comment on them, and transition
their status (open -> changes_requested/approved -> merged/closed).

Status transitions to APPROVED/MERGED are restricted to project
maintainers/owners (or global admins) via require_project_role.
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..dependencies import (
    get_current_user,
    get_project_or_404,
    require_project_member,
    require_project_role,
)

router = APIRouter(prefix="/projects/{project_id}/reviews", tags=["Code Reviews"])


def _get_review_or_404(db: Session, project_id: int, review_id: int) -> models.CodeReview:
    review = (
        db.query(models.CodeReview)
        .filter(
            models.CodeReview.id == review_id,
            models.CodeReview.project_id == project_id,
        )
        .first()
    )
    if not review:
        raise HTTPException(status_code=404, detail="Code review not found")
    return review


@router.post("/", response_model=schemas.CodeReviewOut, status_code=status.HTTP_201_CREATED)
def create_review(
    project_id: int,
    review_in: schemas.CodeReviewCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_project_member),
):
    get_project_or_404(project_id, db)
    review = models.CodeReview(
        project_id=project_id,
        author_id=current_user.id,
        title=review_in.title,
        description=review_in.description,
        source_branch=review_in.source_branch,
        target_branch=review_in.target_branch,
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    return review


@router.get("/", response_model=List[schemas.CodeReviewOut])
def list_reviews(
    project_id: int,
    status_filter: Optional[models.ReviewStatus] = Query(
        None, alias="status", description="Filter by review status"
    ),
    search: Optional[str] = Query(None, description="Search by title"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(20, ge=1, le=100, description="Max records to return"),
    db: Session = Depends(get_db),
):
    get_project_or_404(project_id, db)
    query = db.query(models.CodeReview).filter(models.CodeReview.project_id == project_id)
    if status_filter:
        query = query.filter(models.CodeReview.status == status_filter)
    if search:
        query = query.filter(models.CodeReview.title.ilike(f"%{search}%"))
    return query.offset(skip).limit(limit).all()


@router.get("/{review_id}", response_model=schemas.CodeReviewOut)
def get_review(project_id: int, review_id: int, db: Session = Depends(get_db)):
    return _get_review_or_404(db, project_id, review_id)


@router.patch("/{review_id}/status", response_model=schemas.CodeReviewOut)
def update_review_status(
    project_id: int,
    review_id: int,
    update: schemas.CodeReviewUpdate,
    db: Session = Depends(get_db),
    _: models.User = Depends(
        require_project_role(models.ProjectRole.OWNER, models.ProjectRole.MAINTAINER)
    ),
):
    review = _get_review_or_404(db, project_id, review_id)
    review.status = update.status
    db.commit()
    db.refresh(review)
    return review


@router.post(
    "/{review_id}/comments",
    response_model=schemas.ReviewCommentOut,
    status_code=status.HTTP_201_CREATED,
)
def add_review_comment(
    project_id: int,
    review_id: int,
    comment_in: schemas.ReviewCommentCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_project_member),
):
    _get_review_or_404(db, project_id, review_id)
    comment = models.ReviewComment(
        review_id=review_id, author_id=current_user.id, content=comment_in.content
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment
