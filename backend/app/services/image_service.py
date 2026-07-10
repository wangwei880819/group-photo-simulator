"""图片生成服务"""
import base64
import logging
from typing import Optional
from app.core.tencent_art import get_art_client

logger = logging.getLogger(__name__)

DEFAULT_NEGATIVE = (
    "merged faces, conjoined people, deformed limbs, extra limbs, "
    "blurry faces, distorted faces, wrong number of people, missing person, "
    "ugly, bad anatomy, mutated, poorly drawn, watermark, text, signature"
)


class ImageService:
    def __init__(self):
        self._client = None

    @property
    def client(self):
        if self._client is None:
            self._client = get_art_client()
        return self._client

    async def generate(
        self,
        prompt: str,
        negative_prompt: str = "",
        resolution: str = "1024:1024",
        style: Optional[str] = None,
    ) -> bytes:
        """生成合照图片

        Args:
            prompt: 生图提示词
            negative_prompt: 反向提示词
            resolution: 分辨率
            style: 风格名称（中文）

        Returns:
            图片二进制数据
        """
        neg = negative_prompt or DEFAULT_NEGATIVE
        style_id = self.client.get_style_id(style) if style else None

        try:
            result = self.client.text_to_image(
                prompt=prompt,
                negative_prompt=neg,
                resolution=resolution,
                style=style_id,
                rsp_type="base64",
            )

            # 提取base64图片数据
            result_image = result.get("ResultImage", "")
            if not result_image:
                raise RuntimeError("生图API返回数据为空")

            image_data = base64.b64decode(result_image)
            logger.info(f"图片生成成功，大小: {len(image_data)} bytes")
            return image_data

        except Exception as e:
            logger.error(f"图片生成失败: {e}")
            raise

    async def generate_with_scene_ref(
        self,
        prompt: str,
        scene_image_url: str,
        resolution: str = "1024:1024",
    ) -> bytes:
        """基于场景参考图生成合照

        Args:
            prompt: 生图提示词
            scene_image_url: 场景参考图URL
            resolution: 分辨率

        Returns:
            图片二进制数据
        """
        try:
            result = self.client.image_to_image(
                prompt=prompt,
                image_url=scene_image_url,
                resolution=resolution,
                rsp_type="base64",
            )

            result_image = result.get("ResultImage", "")
            if not result_image:
                raise RuntimeError("图生图API返回数据为空")

            image_data = base64.b64decode(result_image)
            logger.info(f"基于场景参考图生成成功，大小: {len(image_data)} bytes")
            return image_data

        except Exception as e:
            logger.error(f"基于场景参考图生成失败: {e}")
            # 降级为纯文生图
            logger.info("降级为纯文生图模式")
            return await self.generate(prompt=prompt, resolution=resolution)
