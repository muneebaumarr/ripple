import logging
from http import HTTPStatus
from uuid import UUID, uuid4

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException
from starlette.middleware.base import RequestResponseEndpoint

from app.coordination.service import WorkflowError

logger = logging.getLogger(__name__)


class ApiError(BaseModel):
    code: str
    message: str
    correlation_id: UUID


def error_response(
    request: Request, status: int, code: str, message: str, headers: dict[str, str] | None = None
) -> JSONResponse:
    body = ApiError(code=code, message=message, correlation_id=request.state.correlation_id)
    return JSONResponse(status_code=status, content=body.model_dump(mode="json"), headers=headers)


def configure_errors(app: FastAPI) -> None:
    @app.middleware("http")
    async def correlate(request: Request, call_next: RequestResponseEndpoint) -> Response:
        request.state.correlation_id = uuid4()
        try:
            response = await call_next(request)
        except Exception:
            logger.exception("Unhandled API error, correlation ID %s", request.state.correlation_id)
            response = error_response(
                request, 500, "internal_error", "Something went wrong. Please try again."
            )
        response.headers["X-Correlation-ID"] = str(request.state.correlation_id)
        return response

    @app.exception_handler(HTTPException)
    async def handle_http_error(request: Request, exc: HTTPException) -> JSONResponse:
        try:
            status = HTTPStatus(exc.status_code)
        except ValueError:
            status = None
        code = status.name.lower() if status else "http_error"
        message = status.phrase if status else "The request could not be completed."
        return error_response(request, exc.status_code, code, message, exc.headers)

    @app.exception_handler(RequestValidationError)
    async def handle_invalid_request(request: Request, exc: RequestValidationError) -> JSONResponse:
        return error_response(request, 422, "validation_error", "Check the information you entered.")

    @app.exception_handler(WorkflowError)
    async def handle_workflow_error(request: Request, exc: WorkflowError) -> JSONResponse:
        headers = {"WWW-Authenticate": "Bearer"} if exc.status == 401 else None
        return error_response(request, exc.status, exc.code, str(exc), headers)
