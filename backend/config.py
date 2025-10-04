"""
配置文件
"""
from pydantic_settings import BaseSettings
from typing import Optional
import os

# 获取项目根目录
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FILE = os.path.join(BASE_DIR, ".env")


class Settings(BaseSettings):
    """应用配置"""
    
    # 数据库配置
    DATABASE_URL: str = "mysql+pymysql://root:password@localhost:3306/shengdi"
    
    # AI模型配置
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "deepseek-r1"
    DASHSCOPE_API_KEY: Optional[str] = None
    WENXIN_API_KEY: Optional[str] = None
    WENXIN_SECRET_KEY: Optional[str] = None
    
    # 服务器配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # 上传文件配置
    UPLOAD_DIR: str = "./uploads"
    MAX_FILE_SIZE: int = 10485760  # 10MB
    
    class Config:
        env_file = ENV_FILE
        env_file_encoding = 'utf-8'


settings = Settings()

# 打印配置信息（调试用）
if __name__ != "__main__":
    print(f"✅ 配置加载成功")
    print(f"📁 .env文件路径: {ENV_FILE}")
    if settings.DASHSCOPE_API_KEY:
        print(f"🔑 使用阿里百炼API")
    elif settings.OPENAI_API_KEY:
        print(f"🔑 使用OpenAI API")
    else:
        print(f"⚠️  未配置AI API，将使用演示模式")

