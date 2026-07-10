"""合照拍照模拟器 — FastAPI 应用入口"""
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.api.routes import photo, upload, history, knowledge
from app.core.middleware import LoggingMiddleware

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

settings = get_settings()

# 创建 FastAPI 应用
app = FastAPI(
    title="合照拍照模拟器 API",
    description="Group Photo Simulator — AI驱动的智能合照生成平台",
    version="1.0.0",
)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 请求日志中间件
app.add_middleware(LoggingMiddleware)

# 静态文件服务
import os
storage_dir = os.path.abspath(settings.storage_dir)
uploads_dir = os.path.join(storage_dir, "uploads")
results_dir = os.path.join(storage_dir, "results")

os.makedirs(uploads_dir, exist_ok=True)
os.makedirs(results_dir, exist_ok=True)

app.mount("/uploads", StaticFiles(directory=uploads_dir), name="uploads")
app.mount("/results", StaticFiles(directory=results_dir), name="results")

# 注册路由
app.include_router(photo.router, prefix="/api/v1", tags=["照片生成"])
app.include_router(upload.router, prefix="/api/v1", tags=["文件上传"])
app.include_router(history.router, prefix="/api/v1", tags=["历史记录"])
app.include_router(knowledge.router, prefix="/api/v1", tags=["知识库"])


@app.on_event("startup")
async def startup():
    """应用启动时的初始化"""
    logger.info("正在启动合照拍照模拟器服务...")

    # 创建数据库表
    try:
        from app.models.database import engine, Base
        Base.metadata.create_all(bind=engine)
        logger.info("数据库表创建/检查完成")
    except Exception as e:
        logger.warning(f"数据库初始化失败（可忽略，将使用内存模式）: {e}")

    # 加载知识库
    try:
        from app.services.knowledge_service import get_knowledge_service
        ks = get_knowledge_service()
        ks.load_all()
        logger.info("拍照技巧知识库加载完成")
    except Exception as e:
        logger.warning(f"知识库加载失败: {e}")

    logger.info(f"服务启动成功: http://{settings.host}:{settings.port}")
    logger.info("API 文档: http://localhost:8000/docs")


@app.on_event("shutdown")
async def shutdown():
    logger.info("服务正在关闭...")


@app.get("/")
async def root():
    return {
        "service": "合照拍照模拟器 API",
        "version": "1.0.0",
        "status": "running",
    }


@app.get("/health")
async def health_check():
    return JSONResponse({"status": "ok"})


# 开发环境直接运行
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
