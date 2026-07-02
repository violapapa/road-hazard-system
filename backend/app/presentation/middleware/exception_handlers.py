"""HTTP mappings for expected application failures."""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.application.exceptions import (
    AuthenticationError,
    ConflictError,
    FileValidationError,
    InactiveAccountError,
    InvalidOperationError,
    NotFoundError,
    TaskQueueUnavailableError,
)


def register_exception_handlers(application: FastAPI) -> None:
    @application.exception_handler(AuthenticationError)
    async def authentication_error(
        request: Request, exc: AuthenticationError
    ) -> JSONResponse:
        del request
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": str(exc)},
            headers={"WWW-Authenticate": "Bearer"},
        )

    @application.exception_handler(InactiveAccountError)
    async def inactive_account_error(
        request: Request, exc: InactiveAccountError
    ) -> JSONResponse:
        del request
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={"detail": str(exc)},
        )

    @application.exception_handler(ConflictError)
    async def conflict_error(request: Request, exc: ConflictError) -> JSONResponse:
        del request
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": str(exc)},
        )

    @application.exception_handler(NotFoundError)
    async def not_found_error(request: Request, exc: NotFoundError) -> JSONResponse:
        del request
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": str(exc)},
        )

    @application.exception_handler(InvalidOperationError)
    async def invalid_operation_error(
        request: Request, exc: InvalidOperationError
    ) -> JSONResponse:
        del request
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": str(exc)},
        )

    @application.exception_handler(TaskQueueUnavailableError)
    async def task_queue_unavailable_error(
        request: Request, exc: TaskQueueUnavailableError
    ) -> JSONResponse:
        del request
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": str(exc)},
            headers={"Retry-After": "3"},
        )

    @application.exception_handler(FileValidationError)
    async def file_validation_error(
        request: Request, exc: FileValidationError
    ) -> JSONResponse:
        del request
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": str(exc)},
        )
