"""数据库 ORM 模型"""
from sqlalchemy import Column, String, Integer, Text, DateTime, JSON, Float
from sqlalchemy.sql import func
from app.models.database import Base
import uuid


def gen_uuid():
    return uuid.uuid4().hex[:12]


class GenerationTask(Base):
    """生成任务表"""
    __tablename__ = "generation_tasks"

    id = Column(String(32), primary_key=True, default=gen_uuid)
    task_id = Column(String(64), unique=True, index=True, nullable=False)
    status = Column(String(20), default="submitted", index=True)
    # submitted -> processing -> annotating -> completed | failed

    progress = Column(Integer, default=0)
    current_step = Column(String(50), default="")
    step_description = Column(String(200), default="")
    error_message = Column(Text, nullable=True)

    # 用户输入原始数据（JSON）
    input_data = Column(JSON, nullable=True)

    # 生成结果
    output_data = Column(JSON, nullable=True)

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class PhotoRecord(Base):
    """合照历史记录表"""
    __tablename__ = "photo_records"

    id = Column(String(32), primary_key=True, default=gen_uuid)
    task_id = Column(String(64), unique=True, index=True, nullable=False)

    # 用户输入
    description = Column(Text, nullable=False)
    people_count = Column(Integer, default=0)
    scene_type = Column(String(50), default="")
    style = Column(String(20), default="温馨")

    # 图片路径
    image_url = Column(String(500), default="")
    thumb_url = Column(String(500), default="")

    # 标注信息（JSON）
    annotations = Column(JSON, nullable=True)

    # 原始输入（JSON）
    original_input = Column(JSON, nullable=True)

    status = Column(String(20), default="completed")

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
