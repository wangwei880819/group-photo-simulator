"""Pydantic 请求/响应模型"""
from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime


# ==================== 通用响应 ====================

class ApiResponse(BaseModel):
    code: int = 0
    message: str = "success"
    data: Optional[Any] = None


class ErrorCode:
    SUCCESS = 0
    BAD_REQUEST = 40000
    FILE_TOO_LARGE = 40001
    FILE_FORMAT_ERROR = 40002
    CHARACTERS_LIMIT = 40003
    DESCRIPTION_REQUIRED = 40004
    TASK_NOT_FOUND = 40401
    RECORD_NOT_FOUND = 40402
    GENERATION_FAILED = 50001
    API_CALL_FAILED = 50002
    INTERNAL_ERROR = 50000


# ==================== 文件上传 ====================

class UploadResponse(BaseModel):
    file_id: str
    file_url: str
    file_name: str
    file_size: int


# ==================== 人物信息 ====================

class CharacterInput(BaseModel):
    role: str = Field(..., min_length=1, max_length=20, description="角色名，如：爸爸")
    description: str = Field(default="", max_length=200, description="文字描述的人物特征")
    photo_file_key: Optional[str] = Field(default=None, description="已上传的照片文件ID")


class CharacterPosition(BaseModel):
    role: str
    position: str
    visual_description: str = ""


# ==================== 生成任务 ====================

class GenerateRequest(BaseModel):
    description: str = Field(..., min_length=5, max_length=1000, description="拍照诉求描述")
    characters: list[CharacterInput] = Field(default_factory=list, max_length=15, min_length=1)
    scene_image_key: Optional[str] = Field(default=None, description="场景参考图文件ID")
    style: str = Field(default="温馨", description="风格：温馨/正式/活泼/复古/自然")
    resolution: str = Field(default="1024:1024", description="画面比例")


class GenerateResponse(BaseModel):
    task_id: str
    status: str = "submitted"


# ==================== 任务状态 ====================

class TechniqueInfo(BaseModel):
    category: str
    name: str
    description: str


class SceneInfo(BaseModel):
    people_count: int
    scene_type: str
    composition_style: str


class CharacterAnnotated(BaseModel):
    role: str
    position: str


class Annotations(BaseModel):
    characters: list[CharacterAnnotated] = []
    scene: Optional[SceneInfo] = None
    techniques: list[TechniqueInfo] = []


class TaskResult(BaseModel):
    image_url: str
    width: int
    height: int
    annotations: Annotations


class TaskStatusResponse(BaseModel):
    task_id: str
    status: str  # submitted | processing | annotating | completed | failed
    progress: int = 0  # 0-100
    current_step: str = ""  # preparing | optimizing_prompt | generating | annotating | saving
    step_description: str = ""
    tips: str = ""
    result: Optional[TaskResult] = None
    error_message: Optional[str] = None


# ==================== 历史记录 ====================

class HistoryItem(BaseModel):
    id: str
    description: str
    thumb_url: str
    people_count: int
    scene_type: str
    created_at: datetime
    status: str


class HistoryListResponse(BaseModel):
    items: list[HistoryItem]
    total: int
    page: int
    page_size: int
    has_more: bool


class HistoryDetail(BaseModel):
    id: str
    description: str
    image_url: str
    thumb_url: str
    people_count: int
    scene_type: str
    style: str
    annotations: Annotations
    original_input: dict = {}
    created_at: datetime
    status: str


# ==================== 知识库 ====================

class TipResponse(BaseModel):
    tip: str
    category: str
    id: str
