"""腾讯混元生图 API 客户端"""
import json
import base64
import logging
from typing import Optional
from tencentcloud.common import credential
from tencentcloud.common.profile.client_profile import ClientProfile
from tencentcloud.common.profile.http_profile import HttpProfile
from tencentcloud.common.exception.tencent_cloud_sdk_exception import TencentCloudSDKException
from tencentcloud.aiart.v20221229 import aiart_client, models
from app.config import get_settings

logger = logging.getLogger(__name__)


class TencentArtClient:
    """腾讯混元生图客户端"""

    # 预置风格映射
    STYLE_NAMES = {
        "温馨": 101,
        "自然": 201,
        "正式": 301,
        "活泼": 401,
        "复古": 102,
    }

    def __init__(self):
        settings = get_settings()
        self.cred = credential.Credential(
            settings.tencent_secret_id,
            settings.tencent_secret_key,
        )
        http_profile = HttpProfile()
        http_profile.endpoint = settings.aiart_endpoint
        client_profile = ClientProfile()
        client_profile.httpProfile = http_profile

        self.client = aiart_client.AiartClient(
            self.cred, settings.tencent_region, client_profile
        )
        self.default_resolution = settings.default_resolution
        self.default_logo_add = settings.default_logo_add

    def text_to_image(
        self,
        prompt: str,
        negative_prompt: str = "",
        resolution: str = "1024:1024",
        style: Optional[int] = None,
        seed: Optional[int] = None,
        rsp_type: str = "base64",
    ) -> dict:
        """文生图接口

        Args:
            prompt: 图像生成提示词（最多1024字符，建议英文）
            negative_prompt: 反向提示词
            resolution: 分辨率
            style: 预置风格编号
            seed: 随机种子
            rsp_type: 返回格式 "base64" | "url"

        Returns:
            {"ResultImage": "base64..."} 或 {"ResultUrl": "https://..."}
        """
        try:
            req = models.TextToImageRapidRequest()
            req.Prompt = prompt[:1024]
            if negative_prompt:
                req.NegativePrompt = negative_prompt[:1024]
            req.Resolution = resolution
            if style is not None:
                req.Style = style
            if seed is not None:
                req.Seed = seed
            req.RspImgType = rsp_type
            req.LogoAdd = self.default_logo_add
            # 不使用引擎过滤，保持自然
            req.Engine = "1"

            resp = self.client.TextToImageRapid(req)
            result = json.loads(resp.to_json_string())

            return result

        except TencentCloudSDKException as e:
            logger.error(f"混元生图文生图调用失败: {e}")
            raise RuntimeError(f"AI图片生成服务异常: {e}")

    def image_to_image(
        self,
        prompt: str,
        image_url: str,
        resolution: str = "1024:1024",
        rsp_type: str = "base64",
    ) -> dict:
        """图生图接口（基于参考图生成）

        Args:
            prompt: 生成描述
            image_url: 参考图URL
            resolution: 分辨率
            rsp_type: 返回格式

        Returns:
            生成结果
        """
        try:
            req = models.ImageToImageRequest()
            req.Prompt = prompt[:1024]
            image_input = models.Image()
            image_input.Url = image_url
            req.InputImage = image_input
            req.Resolution = resolution
            req.RspImgType = rsp_type
            req.LogoAdd = self.default_logo_add

            resp = self.client.ImageToImage(req)
            result = json.loads(resp.to_json_string())

            return result

        except TencentCloudSDKException as e:
            logger.error(f"混元生图图生图调用失败: {e}")
            raise RuntimeError(f"AI图生图服务异常: {e}")

    def get_style_id(self, style_name: str) -> Optional[int]:
        """获取预置风格编号"""
        return self.STYLE_NAMES.get(style_name)


# 单例
_art_client: Optional[TencentArtClient] = None


def get_art_client() -> TencentArtClient:
    global _art_client
    if _art_client is None:
        _art_client = TencentArtClient()
    return _art_client
