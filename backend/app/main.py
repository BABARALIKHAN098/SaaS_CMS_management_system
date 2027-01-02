import logging
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.academics.router import router as academics_router
from app.api import router as api_router
from app.assignments.router import router as assignments_router
from app.attendance.router import router as attendance_router
from app.auth.router import router as auth_router
from app.core.config import settings
from app.course_resources.router import router as course_resources_router
from app.events.router import router as events_router
from app.faculty.grading_router import router as grading_router
from app.faculty.roll_router import router as roll_router
from app.faculty.router import router as faculty_router
from app.fees.router import router as fees_router
from app.grades.router import router as grades_router
from app.services.router import router as services_router
from app.student_features.router import router as student_features_router
from app.tenants.router import router as tenants_router
from app.timetable.router import router as timetable_router

logger = logging.getLogger(__name__)
app = FastAPI(title="Student Portal API", version=settings.app_version)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip() for origin in settings.allowed_origins.split(",") if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(student_features_router, prefix="/api/v1")
app.include_router(course_resources_router, prefix="/api/v1")
app.include_router(services_router, prefix="/api/v1")
app.include_router(events_router, prefix="/api/v1")
app.include_router(grading_router, prefix="/api/v1")
app.include_router(roll_router, prefix="/api/v1")
app.include_router(faculty_router, prefix="/api/v1")
app.include_router(fees_router, prefix="/api/v1")
app.include_router(grades_router, prefix="/api/v1")
app.include_router(api_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(academics_router, prefix="/api/v1")
app.include_router(attendance_router, prefix="/api/v1")
app.include_router(tenants_router, prefix="/api/v1")
app.include_router(timetable_router, prefix="/api/v1")
app.include_router(assignments_router, prefix="/api/v1")


@app.middleware("http")
async def request_security(request: Request, call_next):
    request_id = str(uuid4())
    request.state.request_id = request_id
    if len(request.url.query) > 2048:
        response = error_response(request, "invalid_request", "Invalid request", 422)
    else:
        try:
            response = await call_next(request)
        except Exception as exc:
            response = await unhandled_exception_handler(request, exc)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Request-ID"] = request_id
    if settings.app_environment == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    route = getattr(request.scope.get("route"), "path", None)
    if request.url.path.startswith(("/api/v1/me", "/api/v1/faculty/", "/api/v1/auth/")):
        response.headers.setdefault("Cache-Control", "no-store")
    logger.info(
        "request request_id=%s method=%s route=%s status=%d",
        request_id,
        request.method,
        route or "unmatched",
        response.status_code,
    )
    return response


def error_response(request: Request, code: str, message: str, status_code: int) -> JSONResponse:
    request_id = getattr(request.state, "request_id", str(uuid4()))
    return JSONResponse(
        status_code=status_code,
        content={"code": code, "message": message, "request_id": request_id},
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    code = str(exc.detail) if isinstance(exc.detail, str) else "http_error"
    messages = {
        "invalid_credentials": ("invalid_credentials", "Invalid credentials"),
        "rate_limited": ("rate_limited", "Too many attempts"),
        "Unauthorized": ("unauthorized", "Unauthorized"),
        "Forbidden": ("forbidden", "Forbidden"),
        "attendance_locked": ("attendance_locked", "The attendance window has closed."),
        "attendance_changed": ("attendance_changed", "The roster changed. Reload before editing."),
        "unavailable_class": ("unavailable_class", "This class cannot be marked now."),
        "incomplete_roster": ("incomplete_roster", "Mark each eligible student exactly once."),
        "not_found": ("not_found", "Not found"),
    }
    messages.update(
        {
            key: (key, value)
            for key, value in {
                "read_only": "Faculty on leave have read-only access.",
                "stale_version": "This record changed. Reload before saving.",
                "assignment_locked": "This assignment is locked.",
                "grading_locked": "Grading opens at the deadline.",
                "review_locked": "Review opens at the deadline.",
                "deadline_locked": "Only an extension before grading is allowed.",
                "weight_exceeded": "Combined weights cannot exceed 100%.",
                "missing_marks": "Enter a mark or absence for each enrolled student.",
                "invalid_pdf": "Choose a valid PDF without encryption or active content.",
                "file_too_large": "The PDF exceeds the campus upload limit.",
                "reason_required": "Enter a reason for changing published marks.",
                "marks_out_of_range": "Check the marks against the total.",
                "ungraded_submissions": "Finish grading or confirm partial publication.",
                "invalid_range": "Check the start, deadline and total marks.",
                "assessment_incompatible": "Choose an unused assessment with a matching total.",
                "grade_through_assignment": "Grade linked work through its assignment.",
                "assessment_in_use": "This assessment already has marks or linked work.",
            }.items()
        }
    )
    code, message = messages.get(code, ("http_error", "Request failed"))
    return error_response(request, code, message, exc.status_code)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return error_response(request, "invalid_request", "Invalid request", 422)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.error(
        "request_failed request_id=%s error_type=%s",
        getattr(request.state, "request_id", "unknown"),
        type(exc).__name__,
    )
    return error_response(request, "internal_error", "Internal server error", 500)
