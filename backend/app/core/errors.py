import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

log = logging.getLogger("app")


class AppError(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status = status
        self.code = code
        self.message = message


def _body(code: str, message: str) -> dict:
    return {"error": {"code": code, "message": message}}


def session_not_found() -> AppError:
    return AppError(404, "session_not_found", "This interview wasn't found. Start a new one.")


def interview_finished() -> AppError:
    return AppError(409, "interview_finished", "This interview has already ended.")


def interview_not_finished() -> AppError:
    return AppError(409, "interview_not_finished", "Finish all questions first.")


def sign_in_required() -> AppError:
    return AppError(401, "sign_in_required", "Please sign in to continue.")


def model_busy() -> AppError:
    return AppError(503, "model_busy", "The AI is busy. Please try again in a moment.")


def model_unavailable() -> AppError:
    return AppError(503, "model_unavailable", "The AI service is unavailable right now.")


def report_invalid() -> AppError:
    return AppError(502, "report_invalid", "We couldn't build your report. Try again.")


def questions_invalid() -> AppError:
    return AppError(502, "questions_invalid", "We couldn't create your questions. Try again.")


def register_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError):
        return JSONResponse(_body(exc.code, exc.message), status_code=exc.status)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError):
        fields = "; ".join(
            f"{'.'.join(str(p) for p in e['loc'][1:])}: {e['msg']}" for e in exc.errors()
        )
        return JSONResponse(_body("validation_error", fields or "Invalid input."), status_code=422)

    @app.exception_handler(Exception)
    async def _unhandled(_: Request, exc: Exception):
        log.exception("Unhandled error")
        return JSONResponse(_body("internal_error", "Something went wrong."), status_code=500)
