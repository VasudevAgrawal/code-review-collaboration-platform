"""
Team discussion routes: create discussion threads and reply to them.
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..dependencies import get_project_or_404, require_project_member

router = APIRouter(prefix="/projects/{project_id}/discussions", tags=["Discussions"])


def _get_discussion_or_404(
    db: Session, project_id: int, discussion_id: int
) -> models.Discussion:
    discussion = (
        db.query(models.Discussion)
        .filter(
            models.Discussion.id == discussion_id,
            models.Discussion.project_id == project_id,
        )
        .first()
    )
    if not discussion:
        raise HTTPException(status_code=404, detail="Discussion not found")
    return discussion


@router.post("/", response_model=schemas.DiscussionOut, status_code=status.HTTP_201_CREATED)
def create_discussion(
    project_id: int,
    discussion_in: schemas.DiscussionCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_project_member),
):
    get_project_or_404(project_id, db)
    discussion = models.Discussion(
        project_id=project_id,
        author_id=current_user.id,
        title=discussion_in.title,
        content=discussion_in.content,
    )
    db.add(discussion)
    db.commit()
    db.refresh(discussion)
    return discussion


@router.get("/", response_model=List[schemas.DiscussionOut])
def list_discussions(
    project_id: int,
    search: Optional[str] = Query(None, description="Search by title"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(20, ge=1, le=100, description="Max records to return"),
    db: Session = Depends(get_db),
):
    get_project_or_404(project_id, db)
    query = db.query(models.Discussion).filter(models.Discussion.project_id == project_id)
    if search:
        query = query.filter(models.Discussion.title.ilike(f"%{search}%"))
    return query.offset(skip).limit(limit).all()


@router.get("/{discussion_id}", response_model=schemas.DiscussionOut)
def get_discussion(project_id: int, discussion_id: int, db: Session = Depends(get_db)):
    return _get_discussion_or_404(db, project_id, discussion_id)


@router.post(
    "/{discussion_id}/comments",
    response_model=schemas.DiscussionCommentOut,
    status_code=status.HTTP_201_CREATED,
)
def add_discussion_comment(
    project_id: int,
    discussion_id: int,
    comment_in: schemas.DiscussionCommentCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_project_member),
):
    _get_discussion_or_404(db, project_id, discussion_id)
    comment = models.DiscussionComment(
        discussion_id=discussion_id,
        author_id=current_user.id,
        content=comment_in.content,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment
