"""核心生成服务 — 编排整个合照生成流程"""
import asyncio
import logging
from typing import Callable, Optional

logger = logging.getLogger(__name__)


class GenerationService:
    """合照生成流程编排服务"""

    def __init__(self):
        self._prompt_service = None
        self._image_service = None
        self._annotation_service = None
        self._knowledge_service = None

    @property
    def prompt_service(self):
        if self._prompt_service is None:
            from app.services.prompt_service import PromptService
            self._prompt_service = PromptService()
        return self._prompt_service

    @property
    def image_service(self):
        if self._image_service is None:
            from app.services.image_service import ImageService
            self._image_service = ImageService()
        return self._image_service

    @property
    def annotation_service(self):
        if self._annotation_service is None:
            from app.services.annotation_service import AnnotationService
            self._annotation_service = AnnotationService()
        return self._annotation_service

    @property
    def knowledge_service(self):
        if self._knowledge_service is None:
            from app.services.knowledge_service import get_knowledge_service
            self._knowledge_service = get_knowledge_service()
        return self._knowledge_service

    async def generate(
        self,
        task_id: str,
        user_input: dict,
        status_callback: Callable,
    ) -> dict:
        """完整生成流程

        Args:
            task_id: 任务ID
            user_input: 用户输入（已预处理）
            status_callback: 异步状态更新回调 (task_id, status, progress, step, description, error=None)

        Returns:
            生成结果 dict
        """
        try:
            # === Step 1: 预处理 ===
            await status_callback(task_id, "processing", 5, "preparing", "正在解析输入...")
            parsed = self._parse_input(user_input)

            # === Step 2: 知识库匹配 ===
            await status_callback(task_id, "processing", 15, "optimizing_prompt", "正在匹配拍照技巧...")
            techniques = self.knowledge_service.match(parsed)
            logger.info(f"[{task_id}] 知识库匹配完成: {len(techniques)}条技巧")

            # === Step 3: AI人物照片分析 ===
            characters = parsed.get("characters", [])
            for i, char in enumerate(characters):
                photo_url = char.get("photo_url")
                if photo_url and not char.get("visual_features"):
                    await status_callback(task_id, "processing", 15 + i * 2,
                                          "optimizing_prompt",
                                          f"正在分析人物照片 ({char.get('role', '')})...")
                    try:
                        from app.core.tencent_hunyuan import get_hunyuan_client
                        client = get_hunyuan_client()
                        features = client.analyze_character_photo(photo_url)
                        if features.get("visual_features"):
                            characters[i]["visual_features"] = features["visual_features"]
                    except Exception as e:
                        logger.warning(f"[{task_id}] 人物照片分析失败: {e}")

            parsed["characters"] = characters

            # === Step 4: Prompt优化 ===
            await status_callback(task_id, "processing", 30, "optimizing_prompt",
                                  "AI正在优化拍照描述...")
            optimized = await self.prompt_service.optimize(
                user_input=parsed,
                techniques=techniques,
            )

            # === Step 5: 图片生成 ===
            await status_callback(task_id, "processing", 50, "generating",
                                  "AI正在生成合照图片...")
            scene_url = parsed.get("scene_image_url")
            resolution = parsed.get("resolution", "1024:1024")

            if scene_url:
                image_data = await self.image_service.generate_with_scene_ref(
                    prompt=optimized["image_prompt"],
                    scene_image_url=scene_url,
                    resolution=resolution,
                )
            else:
                image_data = await self.image_service.generate(
                    prompt=optimized["image_prompt"],
                    negative_prompt=optimized.get("negative_prompt", ""),
                    resolution=resolution,
                    style=parsed.get("style"),
                )

            # === Step 6: 图片标注 ===
            await status_callback(task_id, "annotating", 80, "annotating",
                                  "正在添加标注信息...")
            annotations = self._build_annotations(parsed, techniques, optimized)
            annotated_data = self.annotation_service.annotate(image_data, annotations)

            # === Step 7: 保存结果 ===
            await status_callback(task_id, "completed", 100, "saving",
                                  "正在保存结果...")

            from app.core.storage import save_result_image, get_local_file_url

            rel_path = await save_result_image(annotated_data, task_id)
            image_url = get_local_file_url(rel_path)

            # 图片尺寸
            from PIL import Image
            from io import BytesIO
            img = Image.open(BytesIO(annotated_data))
            width, height = img.size

            return {
                "image_url": image_url,
                "width": width,
                "height": height,
                "image_data": annotated_data,
                "annotations": annotations,
            }

        except Exception as e:
            logger.error(f"[{task_id}] 生成失败: {e}")
            await status_callback(task_id, "failed", 0, "", str(e))
            raise

    def _parse_input(self, user_input: dict) -> dict:
        """解析并标准化用户输入"""
        characters = user_input.get("characters", [])
        people_count = len(characters)

        scene_type = self.knowledge_service.detect_scene(
            user_input.get("description", "")
        )

        return {
            **user_input,
            "people_count": people_count,
            "scene_type": scene_type,
        }

    def _build_annotations(
        self,
        parsed: dict,
        techniques: list[dict],
        optimized: dict,
    ) -> dict:
        """构建标注数据结构"""
        characters = parsed.get("characters", [])
        positions = optimized.get("character_positions", [])

        # 角色位置映射
        char_annotations = []
        for i, char in enumerate(characters):
            pos = positions[i] if i < len(positions) else {}
            char_annotations.append({
                "role": char.get("role", f"人物{i + 1}"),
                "position": pos.get("position", self._estimate_position(i, len(characters))),
            })

        techniques_used = optimized.get("techniques_used", [])
        if not techniques_used:
            techniques_used = [
                {
                    "category": t.get("category_name", t.get("category", "")),
                    "name": t.get("name", ""),
                    "description": t.get("description", ""),
                }
                for t in techniques[:6]
            ]

        return {
            "characters": char_annotations,
            "scene": {
                "people_count": parsed.get("people_count", 0),
                "scene_type": parsed.get("scene_type", "通用"),
                "composition_style": parsed.get("style", "自然温馨"),
            },
            "techniques": techniques_used,
        }

    @staticmethod
    def _estimate_position(index: int, total: int) -> str:
        """估算人物在合照中的位置"""
        if total <= 2:
            return "前排左一" if index == 0 else "前排右一"

        if total <= 5:
            front = min(total, 2)
            back = total - front
            pos_names = []
            if back > 0:
                for i in range(back):
                    pos_names.append(f"后排左{i + 1}" if i < back // 2 else
                                    (f"后排右{back - i}" if i >= back / 2 else "后排中"))
            if front > 0:
                for i in range(front):
                    pos_names.append(f"前排左{i + 1}" if i < front // 2 else
                                    (f"前排右{front - i}" if i >= front / 2 else "前排中"))
        else:
            front = total // 2
            back = total - front
            pos_names = []
            for i in range(front):
                if i == 0:
                    pos_names.append("前排左一")
                elif i == front - 1:
                    pos_names.append("前排右一")
                elif i == front // 2:
                    pos_names.append("前排中")
                else:
                    pos_names.append(f"前排{'左' if i < front // 2 else '右'}{abs(front // 2 - i) + 1}")
            for i in range(back):
                if i == 0:
                    pos_names.append("后排左一")
                elif i == back - 1:
                    pos_names.append("后排右一")
                elif i == back // 2:
                    pos_names.append("后排中")
                else:
                    pos_names.append(f"后排{'左' if i < back // 2 else '右'}{abs(back // 2 - i) + 1}")

        if index < len(pos_names):
            return pos_names[index]
        return f"位置{index + 1}"


# 单例
_generation_service: Optional[GenerationService] = None


def get_generation_service() -> GenerationService:
    global _generation_service
    if _generation_service is None:
        _generation_service = GenerationService()
    return _generation_service
