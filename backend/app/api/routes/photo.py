"""照片生成相关接口"""
import json
import uuid
import logging
import asyncio
from datetime import datetime
from fastapi import APIRouter, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from fastapi import Depends

from app.models.schemas import (
    ApiResponse, ErrorCode, GenerateResponse,
    TaskStatusResponse, TaskResult, Annotations,
    SceneInfo, TechniqueInfo, CharacterAnnotated,
)
from app.models.db_models import GenerationTask, PhotoRecord
from app.api.deps import get_db
from app.core.storage import save_thumbnail, get_local_file_url

router = APIRouter()
logger = logging.getLogger(__name__)

# 内存中的任务状态缓存（简单实现，生产环境应使用Redis）
_task_store: dict[str, dict] = {}


def _gen_task_id() -> str:
    ts = datetime.now().strftime("%Y%m%d%H%M%S")
    uid = uuid.uuid4().hex[:8]
    return f"task_{ts}_{uid}"


async def _update_task_status(
    task_id: str,
    status: str,
    progress: int,
    current_step: str,
    step_description: str,
    error: str = None,
):
    """更新任务状态（内存存储 + 数据库）"""
    now = datetime.now()

    if task_id in _task_store:
        _task_store[task_id].update({
            "status": status,
            "progress": progress,
            "current_step": current_step,
            "step_description": step_description,
            "updated_at": now,
        })
        if error:
            _task_store[task_id]["error_message"] = error

    # 同步更新数据库
    try:
        from app.models.database import SessionLocal
        db = SessionLocal()
        task = db.query(GenerationTask).filter(
            GenerationTask.task_id == task_id
        ).first()
        if task:
            task.status = status
            task.progress = progress
            task.current_step = current_step
            task.step_description = step_description
            if error:
                task.error_message = error
            task.updated_at = now
            db.commit()
        db.close()
    except Exception as e:
        logger.warning(f"任务状态数据库更新失败: {e}")


@router.post("/generate")
async def submit_generate(
    description: str = None,
    characters: str = None,
    scene_image_key: str = None,
    style: str = "温馨",
    resolution: str = "1024:1024",
    background_tasks: BackgroundTasks = None,
):
    """提交合照生成任务

    Content-Type: multipart/form-data

    参数:
        description: 拍照诉求描述 (必填)
        characters: 人物信息JSON字符串 (必填)
        scene_image_key: 场景参考图上传后的文件ID (可选)
        style: 风格 (可选, 默认"温馨")
        resolution: 画面比例 (可选)
    """
    # 校验必填参数
    if not description or len(description.strip()) < 5:
        raise HTTPException(
            status_code=400,
            detail={"code": ErrorCode.DESCRIPTION_REQUIRED, "message": "请至少输入5个字的拍照描述"}
        )

    # 解析人物信息
    chars = []
    if characters:
        try:
            chars = json.loads(characters)
        except json.JSONDecodeError:
            raise HTTPException(
                status_code=400,
                detail={"code": ErrorCode.BAD_REQUEST, "message": "人物信息格式错误"}
            )

    if not chars:
        raise HTTPException(
            status_code=400,
            detail={"code": ErrorCode.BAD_REQUEST, "message": "请至少添加1个人物信息"}
        )

    if len(chars) > 15:
        raise HTTPException(
            status_code=400,
            detail={"code": ErrorCode.CHARACTERS_LIMIT, "message": "最多支持15人"}
        )

    # 生成任务ID
    task_id = _gen_task_id()

    # 构建用户输入
    user_input = {
        "description": description.strip(),
        "characters": chars,
        "scene_image_key": scene_image_key,
        "style": style,
        "resolution": resolution,
    }

    # 如果有场景图，获取URL
    if scene_image_key:
        from app.core.storage import get_upload_path
        ext = "jpg"
        user_input["scene_image_url"] = get_local_file_url(f"uploads/{scene_image_key}.{ext}")
        user_input["has_scene_image"] = True

    # 如果人物有photo_file_key，构建photo_url
    for char in user_input["characters"]:
        pk = char.get("photo_file_key")
        if pk:
            char["photo_url"] = get_local_file_url(f"uploads/{pk}.jpg")

    # 创建任务记录到数据库
    try:
        from app.models.database import SessionLocal
        db = SessionLocal()
        task = GenerationTask(
            task_id=task_id,
            status="submitted",
            progress=0,
            input_data=user_input,
        )
        db.add(task)
        db.commit()
        db.close()
    except Exception as e:
        logger.warning(f"任务数据库创建失败: {e}")

    # 初始化内存状态
    _task_store[task_id] = {
        "task_id": task_id,
        "status": "submitted",
        "progress": 0,
        "current_step": "",
        "step_description": "任务已提交",
        "error_message": None,
        "result": None,
        "tips": "",
        "created_at": datetime.now(),
        "updated_at": datetime.now(),
    }

    # 异步启动生成流程
    background_tasks.add_task(_run_generation, task_id, user_input)

    logger.info(f"任务已提交: {task_id}")
    return ApiResponse(
        code=0,
        message="任务已提交",
        data=GenerateResponse(task_id=task_id, status="submitted"),
    )


@router.get("/task/{task_id}/status", response_model=ApiResponse)
async def get_task_status(task_id: str):
    """查询任务状态"""
    task = _task_store.get(task_id)

    if not task:
        # 尝试从数据库查询
        try:
            from app.models.database import SessionLocal
            db = SessionLocal()
            db_task = db.query(GenerationTask).filter(
                GenerationTask.task_id == task_id
            ).first()
            db.close()

            if db_task:
                # 从数据库恢复状态
                task = {
                    "task_id": db_task.task_id,
                    "status": db_task.status,
                    "progress": db_task.progress,
                    "current_step": db_task.current_step,
                    "step_description": db_task.step_description,
                    "error_message": db_task.error_message,
                    "result": db_task.output_data,
                    "tips": "",
                }
                _task_store[task_id] = task
        except Exception:
            pass

    if not task:
        raise HTTPException(
            status_code=404,
            detail={"code": ErrorCode.TASK_NOT_FOUND, "message": "任务不存在"}
        )

    # 构建响应
    result = None
    if task.get("result"):
        r = task["result"]
        result = TaskResult(
            image_url=r.get("image_url", ""),
            width=r.get("width", 1024),
            height=r.get("height", 1024),
            annotations=Annotations(
                characters=[
                    CharacterAnnotated(**c) for c in r.get("annotations", {}).get("characters", [])
                ],
                scene=SceneInfo(**r.get("annotations", {}).get("scene", {})),
                techniques=[
                    TechniqueInfo(**t) for t in r.get("annotations", {}).get("techniques", [])
                ],
            ),
        )

    status_data = TaskStatusResponse(
        task_id=task["task_id"],
        status=task["status"],
        progress=task["progress"],
        current_step=task.get("current_step", ""),
        step_description=task.get("step_description", ""),
        tips=task.get("tips", ""),
        result=result,
        error_message=task.get("error_message"),
    )

    return ApiResponse(code=0, data=status_data)


async def _run_generation(task_id: str, user_input: dict):
    """后台运行生成流程"""
    from app.services.generation_service import get_generation_service

    try:
        gs = get_generation_service()
        result = await gs.generate(
            task_id=task_id,
            user_input=user_input,
            status_callback=_update_task_status,
        )

        # 保存结果到数据库
        _save_result_to_db(task_id, user_input, result)

        # 更新内存状态
        _task_store[task_id]["result"] = result
        _task_store[task_id]["status"] = "completed"
        _task_store[task_id]["progress"] = 100

        logger.info(f"任务完成: {task_id}")

    except Exception as e:
        logger.error(f"任务失败: {task_id}, 错误: {e}")
        await _update_task_status(task_id, "failed", 0, "", str(e))


def _save_result_to_db(task_id: str, user_input: dict, result: dict):
    """将生成结果保存到历史记录"""
    try:
        from app.models.database import SessionLocal

        annotations = result.get("annotations", {})
        scene = annotations.get("scene", {})
        characters = user_input.get("characters", [])

        # 生成缩略图
        image_data = result.get("image_data")
        thumb_url = ""
        if image_data:
            from app.core.storage import save_thumbnail
            thumb_path = save_thumbnail(image_data, task_id)
            if thumb_path:
                from app.core.storage import get_local_file_url
                thumb_url = get_local_file_url(thumb_path)

        db = SessionLocal()

        record = PhotoRecord(
            task_id=task_id,
            description=user_input.get("description", ""),
            people_count=scene.get("people_count", len(characters)),
            scene_type=scene.get("scene_type", ""),
            style=user_input.get("style", "温馨"),
            image_url=result.get("image_url", ""),
            thumb_url=thumb_url,
            annotations=annotations,
            original_input={
                "description": user_input.get("description", ""),
                "characters": [
                    {"role": c.get("role", ""), "description": c.get("description", "")}
                    for c in characters
                ],
                "style": user_input.get("style", "温馨"),
            },
            status="completed",
        )
        db.add(record)

        # 更新任务记录的output_data
        task = db.query(GenerationTask).filter(
            GenerationTask.task_id == task_id
        ).first()
        if task:
            task.output_data = {
                "image_url": result.get("image_url", ""),
                "annotations": annotations,
            }
            task.status = "completed"
            task.progress = 100

        db.commit()
        db.close()

        logger.info(f"历史记录保存成功: {task_id}")

    except Exception as e:
        logger.error(f"历史记录保存失败: {e}")
