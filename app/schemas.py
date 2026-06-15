"""
Pydantic schemas used for request validation and response serialization.
Kept separate from ORM models to follow separation-of-concerns /
single-responsibility design.
"""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr

from .models import (
    GlobalRole,
    IssuePriority,
    IssueStatus,
    ProjectRole,
    ReviewStatus,
)


# ---------- Auth ----------
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- User ----------
class UserCreate(BaseModel):
    username: str
    email: EmailStr
    full_name: Optional[str] = None
    password: str


class UserOut(BaseModel):
    id: int
    username: str
    email: EmailStr
    full_name: Optional[str] = None
    role: GlobalRole
    is_active: bool

    class Config:
        from_attributes = True


# ---------- Project ----------
class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = None


class ProjectOut(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    owner_id: int

    class Config:
        from_attributes = True


class MemberAdd(BaseModel):
    user_id: int
    role: ProjectRole = ProjectRole.DEVELOPER


class MemberOut(BaseModel):
    id: int
    user_id: int
    role: ProjectRole

    class Config:
        from_attributes = True


# ---------- Code Review ----------
class CodeReviewCreate(BaseModel):
    title: str
    description: Optional[str] = None
    source_branch: Optional[str] = None
    target_branch: str = "main"


class CodeReviewUpdate(BaseModel):
    status: ReviewStatus


class ReviewCommentCreate(BaseModel):
    content: str


class ReviewCommentOut(BaseModel):
    id: int
    author_id: int
    content: str
    created_at: datetime

    class Config:
        from_attributes = True


class CodeReviewOut(BaseModel):
    id: int
    project_id: int
    author_id: int
    title: str
    description: Optional[str] = None
    source_branch: Optional[str] = None
    target_branch: str
    status: ReviewStatus
    created_at: datetime
    comments: List[ReviewCommentOut] = []

    class Config:
        from_attributes = True


# ---------- Issue ----------
class IssueCreate(BaseModel):
    title: str
    description: Optional[str] = None
    priority: IssuePriority = IssuePriority.MEDIUM
    assignee_id: Optional[int] = None


class IssueUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[IssueStatus] = None
    priority: Optional[IssuePriority] = None
    assignee_id: Optional[int] = None


class IssueOut(BaseModel):
    id: int
    project_id: int
    reporter_id: int
    assignee_id: Optional[int] = None
    title: str
    description: Optional[str] = None
    status: IssueStatus
    priority: IssuePriority
    created_at: datetime

    class Config:
        from_attributes = True


# ---------- Discussion ----------
class DiscussionCreate(BaseModel):
    title: str
    content: Optional[str] = None


class DiscussionCommentCreate(BaseModel):
    content: str


class DiscussionCommentOut(BaseModel):
    id: int
    author_id: int
    content: str
    created_at: datetime

    class Config:
        from_attributes = True


class DiscussionOut(BaseModel):
    id: int
    project_id: int
    author_id: int
    title: str
    content: Optional[str] = None
    created_at: datetime
    comments: List[DiscussionCommentOut] = []

    class Config:
        from_attributes = True
