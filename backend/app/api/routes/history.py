"""历史记录接口"""
import logging
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.schemas import (
    ApiResponse, ErrorCode, HistoryItem,
    HistoryListResponse, HistoryDetail, Annotations,
)
from app.models.db_models import PhotoRecord
from app.api.deps import get_db

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/history", response_model=ApiResponse)
async def get_history(
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
):
    """获取历史记录列表（分页）"""
    if page < 1:
        page = 1
    if page_size < 1 or page_size > 50:
        page_size = 20

    # 查询总数
    total = db.query(PhotoRecord).count()

    # 分页查询
    records = (
        db.query(PhotoRecord)
        .order_by(desc(PhotoRecord.created_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    items = [
        HistoryItem(
            id=r.id,
            description=r.description[:50] if r.description else "",
            thumb_url=r.thumb_url or r.image_url,
            people_count=r.people_count or 0,
            scene_type=r.scene_type or "",
            created_at=r.created_at,
            status=r.status or "completed",
        )
        for r in records
    ]

    return ApiResponse(
        code=0,
        data=HistoryListResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            has_more=(page * page_size) < total,
        ),
    )


@router.get("/history/{record_id}", response_model=ApiResponse)
async def get_history_detail(record_id: str, db: Session = Depends(get_db)):
    """获取历史记录详情"""
    record = db.query(PhotoRecord).filter(PhotoRecord.id == record_id).first()

    if not record:
        raise HTTPException(
            status_code=404,
            detail={"code": ErrorCode.RECORD_NOT_FOUND, "message": "记录不存在"}
        )

    return ApiResponse(
        code=0,
        data=HistoryDetail(
            id=record.id,
            description=record.description or "",
            image_url=record.image_url or "",
            thumb_url=record.thumb_url or "",
            people_count=record.people_count or 0,
            scene_type=record.scene_type or "",
            style=record.style or "",
            annotations=record.annotations or {},
            original_input=record.original_input or {},
            created_at=record.created_at,
            status=record.status or "completed",
        ),
    )


@router.delete("/history/{record_id}", response_model=ApiResponse)
async def delete_history(record_id: str, db: Session = Depends(get_db)):
    """删除历史记录"""
    record = db.query(PhotoRecord).filter(PhotoRecord.id == record_id).first()

    if not record:
        raise HTTPException(
            status_code=404,
            detail={"code": ErrorCode.RECORD_NOT_FOUND, "message": "记录不存在"}
        )

    db.delete(record)
    db.commit()

    return ApiResponse(code=0, message="删除成功")
