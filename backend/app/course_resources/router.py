from datetime import UTC, datetime
from typing import Annotated, Literal
from urllib.parse import urlsplit
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_role
from app.core.files import pdf_attachment
from app.core.security import CurrentContext
from app.course_resources.repository import CourseResourcesRepository

router = APIRouter()
StudentContext = Annotated[CurrentContext, Depends(require_role("student"))]
Database = Annotated[Session, Depends(get_db)]


class SyllabusItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    overview: str
    outcomes: str
    grading: str


class SyllabusResponse(BaseModel):
    syllabus: SyllabusItem | None


class MaterialItem(BaseModel):
    id: UUID
    parent_id: UUID | None
    kind: Literal["folder", "link", "pdf"]
    title: str
    url: str | None


class MaterialList(BaseModel):
    items: list[MaterialItem]


class SessionItem(BaseModel):
    title: str
    starts_at: datetime
    url: str


class SessionList(BaseModel):
    items: list[SessionItem]


def https_url(value: str | None) -> str | None:
    if value is None or any(char.isspace() or char == chr(92) or ord(char) < 32 for char in value):
        return None
    try:
        parsed = urlsplit(value)
        if (
            parsed.scheme == "https"
            and parsed.hostname
            and not parsed.username
            and not parsed.password
        ):
            return value
    except ValueError:
        return None
    return None


def get_resources(enrollment_id: UUID, context: StudentContext, db: Database):
    repository = CourseResourcesRepository(db, context.tenant_id)
    offering = repository.enrolled_offering(context.student_id, enrollment_id)
    if offering is None:
        raise HTTPException(status_code=404, detail="not_found")
    return repository, offering


EnrollmentResources = Annotated[tuple[CourseResourcesRepository, UUID], Depends(get_resources)]


@router.get("/me/enrollments/{enrollment_id}/syllabus")
def get_syllabus(resources: EnrollmentResources) -> SyllabusResponse:
    repository, offering = resources
    syllabus = repository.syllabus(offering)
    return SyllabusResponse(syllabus=SyllabusItem.model_validate(syllabus) if syllabus else None)


@router.get("/me/enrollments/{enrollment_id}/contents")
def get_contents(resources: EnrollmentResources) -> MaterialList:
    repository, offering = resources
    return MaterialList(
        items=[
            MaterialItem(
                id=item.id,
                parent_id=item.parent_id,
                kind=item.kind,
                title=item.title,
                url=https_url(item.url),
            )
            for item in repository.materials(offering)
        ]
    )


@router.get("/me/enrollments/{enrollment_id}/contents/{item_id}/file", response_class=Response)
def get_material_file(item_id: UUID, resources: EnrollmentResources) -> Response:
    repository, offering = resources
    item = repository.file(offering, item_id)
    if item is None or item.file_content is None:
        raise HTTPException(status_code=404, detail="not_found")
    return pdf_attachment(item.file_content, item.file_name or "course-material.pdf")


@router.get("/me/enrollments/{enrollment_id}/online-classes")
def get_online_classes(resources: EnrollmentResources) -> SessionList:
    repository, offering = resources
    return SessionList(
        items=[
            SessionItem(
                title=item.title,
                starts_at=item.starts_at.replace(tzinfo=UTC)
                if item.starts_at.tzinfo is None
                else item.starts_at.astimezone(UTC),
                url=url,
            )
            for item in repository.sessions(offering)
            if (url := https_url(item.url)) is not None
        ]
    )
