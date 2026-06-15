"""
ORM models for the Code Review & Collaboration Platform.

Demonstrates Object-Oriented Design through a base mixin class
(TimestampMixin) and clear separation of entities: Users, Projects,
Project Membership (for role-based access control), Code Reviews,
Issues, and Discussions.
"""

import enum

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import relationship

from .database import Base


class TimestampMixin:
    """Reusable mixin that adds created_at / updated_at columns."""

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class GlobalRole(str, enum.Enum):
    """Platform-wide role, independent of any single project."""

    ADMIN = "admin"
    USER = "user"


class ProjectRole(str, enum.Enum):
    """Role of a user within a specific project (RBAC)."""

    OWNER = "owner"
    MAINTAINER = "maintainer"
    DEVELOPER = "developer"
    VIEWER = "viewer"


class ReviewStatus(str, enum.Enum):
    OPEN = "open"
    CHANGES_REQUESTED = "changes_requested"
    APPROVED = "approved"
    MERGED = "merged"
    CLOSED = "closed"


class IssueStatus(str, enum.Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    CLOSED = "closed"


class IssuePriority(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(120), nullable=True)
    role = Column(Enum(GlobalRole), default=GlobalRole.USER, nullable=False)
    is_active = Column(Boolean, default=True)

    memberships = relationship("ProjectMember", back_populates="user")


class Project(Base, TimestampMixin):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), unique=True, index=True, nullable=False)
    description = Column(Text, nullable=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    owner = relationship("User", foreign_keys=[owner_id])
    members = relationship(
        "ProjectMember", back_populates="project", cascade="all, delete-orphan"
    )
    reviews = relationship(
        "CodeReview", back_populates="project", cascade="all, delete-orphan"
    )
    issues = relationship(
        "Issue", back_populates="project", cascade="all, delete-orphan"
    )
    discussions = relationship(
        "Discussion", back_populates="project", cascade="all, delete-orphan"
    )


class ProjectMember(Base, TimestampMixin):
    """Join table that grants a User a specific ProjectRole on a Project."""

    __tablename__ = "project_members"
    __table_args__ = (UniqueConstraint("project_id", "user_id", name="uq_member"),)

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    role = Column(Enum(ProjectRole), default=ProjectRole.DEVELOPER, nullable=False)

    project = relationship("Project", back_populates="members")
    user = relationship("User", back_populates="memberships")


class CodeReview(Base, TimestampMixin):
    """Represents a pull-request style code review."""

    __tablename__ = "code_reviews"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    source_branch = Column(String(120), nullable=True)
    target_branch = Column(String(120), default="main")
    status = Column(Enum(ReviewStatus), default=ReviewStatus.OPEN, nullable=False)

    project = relationship("Project", back_populates="reviews")
    author = relationship("User", foreign_keys=[author_id])
    comments = relationship(
        "ReviewComment", back_populates="review", cascade="all, delete-orphan"
    )


class ReviewComment(Base, TimestampMixin):
    __tablename__ = "review_comments"

    id = Column(Integer, primary_key=True, index=True)
    review_id = Column(Integer, ForeignKey("code_reviews.id"), nullable=False)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    content = Column(Text, nullable=False)

    review = relationship("CodeReview", back_populates="comments")
    author = relationship("User", foreign_keys=[author_id])


class Issue(Base, TimestampMixin):
    __tablename__ = "issues"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    reporter_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    assignee_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(Enum(IssueStatus), default=IssueStatus.OPEN, nullable=False)
    priority = Column(Enum(IssuePriority), default=IssuePriority.MEDIUM, nullable=False)

    project = relationship("Project", back_populates="issues")
    reporter = relationship("User", foreign_keys=[reporter_id])
    assignee = relationship("User", foreign_keys=[assignee_id])


class Discussion(Base, TimestampMixin):
    """A team discussion thread within a project."""

    __tablename__ = "discussions"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=True)

    project = relationship("Project", back_populates="discussions")
    author = relationship("User", foreign_keys=[author_id])
    comments = relationship(
        "DiscussionComment", back_populates="discussion", cascade="all, delete-orphan"
    )


class DiscussionComment(Base, TimestampMixin):
    __tablename__ = "discussion_comments"

    id = Column(Integer, primary_key=True, index=True)
    discussion_id = Column(Integer, ForeignKey("discussions.id"), nullable=False)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    content = Column(Text, nullable=False)

    discussion = relationship("Discussion", back_populates="comments")
    author = relationship("User", foreign_keys=[author_id])
