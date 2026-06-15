"""
Project routes: create projects and manage project membership
(the basis of role-based access control for reviews/issues/discussions).
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..dependencies import (
    get_current_user,
    get_membership,
    get_project_or_404,
    require_project_role,
)

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post("/", response_model=schemas.ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    project_in: schemas.ProjectCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    if db.query(models.Project).filter(models.Project.name == project_in.name).first():
        raise HTTPException(status_code=400, detail="Project name already exists")

    project = models.Project(
        name=project_in.name,
        description=project_in.description,
        owner_id=current_user.id,
    )
    db.add(project)
    db.commit()
    db.refresh(project)

    # The creator automatically becomes the project owner (highest privilege).
    membership = models.ProjectMember(
        project_id=project.id, user_id=current_user.id, role=models.ProjectRole.OWNER
    )
    db.add(membership)
    db.commit()
    return project


@router.get("/", response_model=List[schemas.ProjectOut])
def list_projects(
    search: Optional[str] = Query(None, description="Search by project name"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(20, ge=1, le=100, description="Max records to return"),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    Returns projects the current user is a member of.
    Admins can see every project on the platform.
    """
    query = db.query(models.Project)

    if current_user.role != models.GlobalRole.ADMIN:
        query = query.join(models.ProjectMember).filter(
            models.ProjectMember.user_id == current_user.id
        )

    if search:
        query = query.filter(models.Project.name.ilike(f"%{search}%"))

    return query.offset(skip).limit(limit).all()


@router.get("/{project_id}", response_model=schemas.ProjectOut)
def get_project(project_id: int, db: Session = Depends(get_db)):
    return get_project_or_404(project_id, db)


@router.post(
    "/{project_id}/members",
    response_model=schemas.MemberOut,
    status_code=status.HTTP_201_CREATED,
)
def add_member(
    project_id: int,
    member_in: schemas.MemberAdd,
    db: Session = Depends(get_db),
    _: models.User = Depends(
        require_project_role(models.ProjectRole.OWNER, models.ProjectRole.MAINTAINER)
    ),
):
    get_project_or_404(project_id, db)

    if not db.query(models.User).filter(models.User.id == member_in.user_id).first():
        raise HTTPException(status_code=404, detail="User not found")

    if get_membership(db, project_id, member_in.user_id):
        raise HTTPException(status_code=400, detail="User is already a member")

    membership = models.ProjectMember(
        project_id=project_id, user_id=member_in.user_id, role=member_in.role
    )
    db.add(membership)
    db.commit()
    db.refresh(membership)
    return membership


@router.get("/{project_id}/members", response_model=List[schemas.MemberOut])
def list_members(project_id: int, db: Session = Depends(get_db)):
    get_project_or_404(project_id, db)
    return (
        db.query(models.ProjectMember)
        .filter(models.ProjectMember.project_id == project_id)
        .all()
    )