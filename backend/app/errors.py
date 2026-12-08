from fastapi import Request
from fastapi.responses import JSONResponse


class AppError(Exception):
    """Domain/HTTP error carrying status code and machine-readable error code."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
    """Serialize AppError into consistent JSON payload."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.code, "message": exc.message},
    )
