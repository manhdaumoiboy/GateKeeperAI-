import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.core.config import settings
from backend.core.database import engine
from backend.core.enums import ErrorCode
from backend.core.exceptions import AppException
from backend.core.responses import error_response
from backend.models import Base
from backend.api.routers import auth

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Tạo tất cả các bảng trong DB khi startup
    Base.metadata.create_all(bind=engine)
    yield
    # Có thể thêm logic shutdown ở đây nếu cần

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # TODO: Chỉ định miền cụ thể ở môi trường production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(AppException)
async def app_exception_handler(request, exc: AppException):
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response(code=exc.error_code, message=exc.message)
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content=error_response(code=ErrorCode.VALIDATION_ERROR, message="Dữ liệu đầu vào không hợp lệ")
    )

@app.exception_handler(Exception)
async def global_exception_handler(request, exc: Exception):
    logger.error(f"Lỗi hệ thống không lường trước: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content=error_response(code="INTERNAL_SERVER_ERROR", message="Đã xảy ra lỗi hệ thống")
    )

@app.get("/health")
def health_check():
    return {"status": "ok", "version": settings.VERSION}

app.include_router(auth.router, prefix=settings.API_V1_STR)
# app.include_router(passes.router, prefix=f"{settings.API_V1_STR}/passes", tags=["passes"])
# app.include_router(chat.router, prefix="/chat", tags=["chat"])

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
