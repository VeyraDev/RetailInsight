from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.auth.router import router as auth_router
from app.charts.router import router as charts_router
from app.cleaning.router import router as cleaning_router
from app.datasets.router import router as datasets_router
from app.exports.router import router as exports_router
from app.logs.router import router as logs_router
from app.ml.router import router as ml_router
from app.quality.router import router as quality_router
from app.statistics.router import router as statistics_router
from app.core.config import get_settings
from app.datasets.loader import DatasetFileNotFoundError


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    settings.ensure_storage_dirs()
    yield


app = FastAPI(
    title="RetailInsight API",
    description="零售销售场景交互式数据分析平台",
    version="0.1.0",
    lifespan=lifespan,
)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(datasets_router)
app.include_router(quality_router)
app.include_router(cleaning_router)
app.include_router(statistics_router)
app.include_router(logs_router)
app.include_router(ml_router)
app.include_router(charts_router)
app.include_router(exports_router)


@app.exception_handler(DatasetFileNotFoundError)
async def dataset_file_not_found_handler(_request: Request, exc: DatasetFileNotFoundError):
    return JSONResponse(
        status_code=404,
        content={"code": 404, "data": None, "msg": str(exc)},
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException):
    detail = exc.detail if isinstance(exc.detail, str) else str(exc.detail)
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.status_code, "data": None, "msg": detail},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"code": 422, "data": None, "msg": "请求参数校验失败"},
    )


@app.get("/api/health")
def health():
    return {"code": 0, "data": {"status": "ok"}, "msg": "ok"}
