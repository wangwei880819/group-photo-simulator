"""文件上传接口"""
import logging
from fastapi import APIRouter, UploadFile, File, HTTPException
from app.models.schemas import ApiResponse, ErrorCode
from app.core.storage import save_upload
from app.config import get_settings

router = APIRouter()
logger = logging.getLogger(__name__)
settings = get_settings()


@router.post("/upload", response_model=ApiResponse)
async def upload_file(file: UploadFile = File(...)):
    """上传图片文件

    - 支持格式: jpg, png, webp
    - 最大大小: 10MB
    """
    # 校验文件类型
    content_type = file.content_type or ""
    if content_type not in settings.allowed_image_types:
        raise HTTPException(
            status_code=400,
            detail={
                "code": ErrorCode.FILE_FORMAT_ERROR,
                "message": f"不支持的文件格式: {content_type}，仅支持 jpg/png/webp"
            }
        )

    # 读取文件内容
    file_data = await file.read()

    # 校验大小
    if len(file_data) > settings.max_upload_size:
        raise HTTPException(
            status_code=400,
            detail={
                "code": ErrorCode.FILE_TOO_LARGE,
                "message": f"文件过大，最大支持 {settings.max_upload_size // 1024 // 1024}MB"
            }
        )

    # 保存文件
    filename = file.filename or "unnamed.jpg"
    result = await save_upload(file_data, filename)

    logger.info(f"文件上传成功: {result['file_id']} ({filename}, {result['file_size']} bytes)")

    return ApiResponse(code=0, message="上传成功", data=result)
