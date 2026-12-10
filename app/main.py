# app/main.py
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.database import Base, engine
from app.models import students, users  # noqa: F401
from app.routers import auth as auth_router, students as students_router
from app.utils.exceptions import AppException
from app.utils.limiter import limiter

tags_metadata = [
    {
        "name": "Students",
        "description": "Operations to manage student records including creation, retrieval, updates, and deletion.",
    },
    {
        "name": "Authentication",
        "description": "Identity verification, token generation, and securing endpoints via JWT.",
    },
]

app = FastAPI(
    title="Student Database API",
    description="""
    A high-performance, professional **FastAPI** backend for managing student enrollment, academic standings, and grade details.

    ### Key Features:
    * **Robust Security:** Endpoints are secured using **JWT (OAuth2)** Bearer tokens.
    * **Strict Validation:** GPA and grade levels are automatically validated using strict **Pydantic** schemas.
    * **Safe Deletions:** Business logic prevents deleting actively enrolled students to ensure data integrity.

    _Designed and built following industrial-grade API design patterns._
    """,
    version="1.0.0",
    openapi_tags=tags_metadata,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

allowed_origins = [
    "http://localhost:8501",  # Streamlit
    "http://localhost:3000",  # React
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)

app.include_router(auth_router.router, prefix="/auth", tags=["Authentication"])
app.include_router(students_router.router, prefix="/students", tags=["Students"])


@app.get("/")
def root():
    return {"message": "Secured Student Manager API is online!"}


@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": True,
            "detail": exc.detail,
            "status_code": exc.status_code,
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = []
    for error in exc.errors():
        errors.append(
            {
                "field": " → ".join(str(loc) for loc in error["loc"]),
                "message": error["msg"],
                "type": error["type"],
            }
        )
    return JSONResponse(
        status_code=422,
        content={
            "error": True,
            "detail": "Validation failed",
            "errors": errors,
        },
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={
            "error": True,
            "detail": "An internal server error occurred",
            "status_code": 500,
        },
    )