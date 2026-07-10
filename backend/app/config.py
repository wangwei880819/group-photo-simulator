"""应用配置管理"""
from pydantic_settings import BaseSettings
from functools import lru_cache
import os


class Settings(BaseSettings):
    # 腾讯云配置
    tencent_secret_id: str = ""
    tencent_secret_key: str = ""
    tencent_region: str = "ap-guangzhou"

    # 混元大模型配置
    hunyuan_model: str = "hunyuan-pro"
    hunyuan_endpoint: str = "hunyuan.tencentcloudapi.com"

    # 混元生图配置
    aiart_endpoint: str = "aiart.tencentcloudapi.com"
    default_resolution: str = "1024:1024"
    default_logo_add: int = 1

    # 数据库
    database_url: str = "sqlite:///./storage/app.db"

    # 文件存储
    storage_dir: str = "./storage"
    max_upload_size: int = 10 * 1024 * 1024  # 10MB
    allowed_image_types: list[str] = ["image/jpeg", "image/png", "image/webp"]

    # 服务配置
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = True

    # 图片尺寸配置
    thumbnail_size: tuple[int, int] = (300, 300)

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
