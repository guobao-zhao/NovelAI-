"""
FastAPI主应用入口
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from api import classic, user_chapter, outline, chat
from config import settings

# 创建FastAPI应用
app = FastAPI(
    title="圣地 - 小说创作AI辅助系统",
    description="基于大模型的智能小说创作辅助系统",
    version="1.0.0"
)

# 配置CORS（允许前端跨域访问）
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173", 
        "http://127.0.0.1:5173",
        "null"  # 允许本地文件访问（file:// 协议）
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],  # 暴露所有响应头
)

# 注册路由
app.include_router(classic.router)
app.include_router(user_chapter.router)
app.include_router(outline.router)
app.include_router(chat.router)

# 创建上传目录
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(os.path.join(settings.UPLOAD_DIR, "classic"), exist_ok=True)
os.makedirs(os.path.join(settings.UPLOAD_DIR, "user"), exist_ok=True)


@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "欢迎使用 - 小说创作AI辅助系统",
        "version": "1.0.0",
        "docs": "/docs",
        "status": "running"
    }


@app.get("/api/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "database": "connected",
        "ai_service": "available" if settings.OPENAI_API_KEY else "demo_mode"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True
    )

