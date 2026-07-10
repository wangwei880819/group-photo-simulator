"""知识库接口"""
import logging
from fastapi import APIRouter
from app.models.schemas import ApiResponse
from app.services.knowledge_service import get_knowledge_service

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/knowledge/tips", response_model=ApiResponse)
async def get_random_tip():
    """获取随机拍照小贴士"""
    ks = get_knowledge_service()
    tip = ks.get_random_tip()

    if tip:
        return ApiResponse(code=0, data=tip)
    return ApiResponse(code=0, data={
        "id": "tip_default",
        "category": "通用",
        "tip": "三角形构图是最经典的多人合照构图方式。将人物按照高矮错落排列，视觉上形成三角形，让画面稳定而有张力。"
    })


@router.get("/knowledge/categories", response_model=ApiResponse)
async def get_categories():
    """获取所有技巧分类"""
    ks = get_knowledge_service()
    categories = ks.get_categories()
    return ApiResponse(code=0, data=categories)
