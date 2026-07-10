"""文件存储服务"""
import os
import uuid
import aiofiles
from datetime import datetime
from pathlib import Path
from PIL import Image
from io import BytesIO
from app.config import get_settings

settings = get_settings()


def _ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)


def generate_file_id() -> str:
    """生成唯一文件ID"""
    ts = datetime.now().strftime("%Y%m%d%H%M%S")
    uid = uuid.uuid4().hex[:8]
    return f"upload_{ts}_{uid}"


def get_upload_path(file_id: str, ext: str = "jpg") -> str:
    return os.path.join(settings.storage_dir, "uploads", f"{file_id}.{ext}")


def get_result_path(file_id: str, ext: str = "png") -> str:
    return os.path.join(settings.storage_dir, "results", f"{file_id}.{ext}")


def get_thumb_path(file_id: str) -> str:
    return os.path.join(settings.storage_dir, "results", f"{file_id}_thumb.jpg")


def get_static_url(rel_path: str) -> str:
    """获取静态文件访问URL（需要根据部署环境配置base URL）"""
    base = os.environ.get("BASE_URL", "http://localhost:8000")
    return f"{base}/{rel_path}"


async def save_upload(file_data: bytes, original_filename: str) -> dict:
    """保存上传文件

    Returns:
        {"file_id": str, "file_url": str, "file_name": str, "file_size": int}
    """
    _ensure_dir(os.path.join(settings.storage_dir, "uploads"))

    file_id = generate_file_id()
    ext = Path(original_filename).suffix.lower().lstrip(".") or "jpg"
    save_path = get_upload_path(file_id, ext)

    async with aiofiles.open(save_path, "wb") as f:
        await f.write(file_data)

    file_url = get_static_url(f"uploads/{file_id}.{ext}")

    return {
        "file_id": file_id,
        "file_url": file_url,
        "file_name": original_filename,
        "file_size": len(file_data),
    }


async def save_result_image(image_data: bytes, task_id: str) -> str:
    """保存生成的合照图片

    Returns:
        图片相对路径
    """
    _ensure_dir(os.path.join(settings.storage_dir, "results"))

    filepath = get_result_path(task_id)
    async with aiofiles.open(filepath, "wb") as f:
        await f.write(image_data)

    return f"results/{task_id}.png"


def save_thumbnail(image_data: bytes, record_id: str) -> str:
    """生成并保存缩略图（同步版本）

    Returns:
        缩略图相对路径
    """
    _ensure_dir(os.path.join(settings.storage_dir, "results"))

    try:
        img = Image.open(BytesIO(image_data))
        img.thumbnail(settings.thumbnail_size, Image.LANCZOS)

        thb_path = get_thumb_path(record_id)
        img.save(thb_path, "JPEG", quality=80)

        return f"results/{record_id}_thumb.jpg"
    except Exception:
        return ""


def get_local_file_url(relative_path: str) -> str:
    """获取文件本地访问URL"""
    base = os.environ.get("BASE_URL", "http://localhost:8000")
    return f"{base}/{relative_path}"
