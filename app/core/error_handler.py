from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
import logging
import traceback

logger = logging.getLogger(__name__)

# Middleware global untuk menangani semua error dengan format JSON yang konsisten.
class ExceptionMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        try:
            response = await call_next(request)
            return response

        except HTTPException as e:
            # Tangani error bawaan FastAPI
            logger.warning(f"HTTPException: {e.detail}")
            return JSONResponse(
                status_code=e.status_code,
                content={
                    "status": "error",
                    "code": e.status_code,
                    "message": e.detail
                }
            )

        except Exception as e:
            # Tangani error tak terduga (misalnya error OpenAI atau DB)
            error_trace = traceback.format_exc()
            logger.error(f"Unhandled Exception: {str(e)}\n{error_trace}")
            return JSONResponse(
                status_code=500,
                content={
                    "status": "error",
                    "code": 500,
                    "message": "Internal Server Error",
                    "detail": str(e)
                }
            )
