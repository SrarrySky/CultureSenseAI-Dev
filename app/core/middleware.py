import time
import logging
from collections import defaultdict
from threading import Lock
from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


class LoginRateLimiter:
    _instance = None
    _lock = Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._attempts = defaultdict(list)
                    cls._instance._blocked = defaultdict(float)
        return cls._instance
    
    def is_blocked(self, ip: str) -> bool:
        current_time = time.time()
        if ip in self._blocked:
            if current_time < self._blocked[ip]:
                return True
            else:
                del self._blocked[ip]
        return False
    
    def get_remaining_block_time(self, ip: str) -> int:
        if ip in self._blocked:
            remaining = self._blocked[ip] - time.time()
            return max(0, int(remaining))
        return 0
    
    def record_attempt(self, ip: str, max_requests: int = 5, window_seconds: int = 300) -> tuple:
        current_time = time.time()
        
        self._attempts[ip] = [
            t for t in self._attempts[ip] 
            if current_time - t < window_seconds
        ]
        
        self._attempts[ip].append(current_time)
        
        if len(self._attempts[ip]) > max_requests:
            block_until = current_time + window_seconds
            self._blocked[ip] = block_until
            return False, len(self._attempts[ip]), window_seconds
        
        return True, len(self._attempts[ip]), max_requests - len(self._attempts[ip])
    
    def clear_attempts(self, ip: str):
        if ip in self._attempts:
            del self._attempts[ip]
        if ip in self._blocked:
            del self._blocked[ip]


login_rate_limiter = LoginRateLimiter()

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        
        request_id = request.headers.get("X-Request-ID", "-")
        client_ip = request.client.host if request.client else "-"
        method = request.method
        path = request.url.path
        
        logger.info(f"[{request_id}] {client_ip} - {method} {path} - Started")
        
        try:
            response = await call_next(request)
            process_time = (time.time() - start_time) * 1000
            logger.info(
                f"[{request_id}] {client_ip} - {method} {path} - "
                f"Completed {response.status_code} in {process_time:.2f}ms"
            )
            response.headers["X-Process-Time"] = f"{process_time:.2f}ms"
            return response
        except Exception as e:
            process_time = (time.time() - start_time) * 1000
            logger.error(
                f"[{request_id}] {client_ip} - {method} {path} - "
                f"Error: {str(e)} in {process_time:.2f}ms"
            )
            raise

class ErrorHandlerMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        try:
            return await call_next(request)
        except StarletteHTTPException as e:
            logger.warning(f"HTTP Exception: {e.status_code} - {e.detail}")
            return JSONResponse(
                status_code=e.status_code,
                content={
                    "error": True,
                    "message": e.detail,
                    "status_code": e.status_code
                }
            )
        except RequestValidationError as e:
            logger.warning(f"Validation Error: {e.errors()}")
            return JSONResponse(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                content={
                    "error": True,
                    "message": "请求参数验证失败",
                    "details": e.errors()
                }
            )
        except Exception as e:
            logger.error(f"Unhandled Exception: {str(e)}", exc_info=True)
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "error": True,
                    "message": "服务器内部错误",
                    "status_code": 500
                }
            )

async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": True,
            "message": "请求参数验证失败",
            "details": exc.errors()
        }
    )

async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": True,
            "message": exc.detail,
            "status_code": exc.status_code
        }
    )
