"""腾讯混元大模型客户端 — ChatCompletions + 视觉分析"""
import json
import logging
from typing import Optional
from tencentcloud.common import credential
from tencentcloud.common.profile.client_profile import ClientProfile
from tencentcloud.common.profile.http_profile import HttpProfile
from tencentcloud.common.exception.tencent_cloud_sdk_exception import TencentCloudSDKException
from tencentcloud.hunyuan.v20230901 import hunyuan_client, models
from app.config import get_settings

logger = logging.getLogger(__name__)


class HunyuanClient:
    """混元大模型客户端"""

    def __init__(self):
        settings = get_settings()
        self.cred = credential.Credential(
            settings.tencent_secret_id,
            settings.tencent_secret_key,
        )
        http_profile = HttpProfile()
        http_profile.endpoint = settings.hunyuan_endpoint
        client_profile = ClientProfile()
        client_profile.httpProfile = http_profile

        self.client = hunyuan_client.HunyuanClient(
            self.cred, settings.tencent_region, client_profile
        )
        self.model = settings.hunyuan_model

    def chat(self, system_prompt: str, user_prompt: str,
             temperature: float = 0.7, max_tokens: int = 4096) -> str:
        """调用混元大模型 ChatCompletions

        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
            temperature: 温度参数 (0-2)
            max_tokens: 最大输出token数

        Returns:
            模型返回的文本内容
        """
        try:
            req = models.ChatCompletionsRequest()
            req.Model = self.model

            messages = []
            if system_prompt:
                messages.append(models.Message(Role="system", Content=system_prompt))
            messages.append(models.Message(Role="user", Content=user_prompt))
            req.Messages = messages

            req.Temperature = temperature
            req.TopP = 0.8

            resp = self.client.ChatCompletions(req)
            result = json.loads(resp.to_json_string())

            # 提取回复内容
            choices = result.get("Choices", [])
            if choices:
                return choices[0].get("Message", {}).get("Content", "")

            return ""

        except TencentCloudSDKException as e:
            logger.error(f"混元大模型调用失败: {e}")
            raise RuntimeError(f"AI Prompt优化服务异常: {e}")

    def analyze_character_photo(self, photo_url: str) -> dict:
        """使用混元视觉能力分析人物照片，提取外貌特征

        Args:
            photo_url: 人物照片URL

        Returns:
            {"visual_features": "外貌描述文本"}
        """
        try:
            prompt = (
                "请详细描述这张人物照片中的主角外貌特征，"
                "用简洁的短语列出以下信息："
                "大致年龄范围、性别、发型和发色、面部特征（是否戴眼镜等）、"
                "服装款式和颜色、体型特征、整体气质。"
                "请控制在100字以内。"
            )

            req = models.ChatCompletionsRequest()
            req.Model = self.model

            # 构建包含图片的消息
            image_message = models.Message(
                Role="user",
                Contents=[
                    models.Content(Type="text", Text=prompt),
                    models.Content(Type="image_url", ImageUrl=models.ImageUrl(Url=photo_url)),
                ],
            )
            req.Messages = [image_message]
            req.Temperature = 0.3

            resp = self.client.ChatCompletions(req)
            result = json.loads(resp.to_json_string())

            choices = result.get("Choices", [])
            features = choices[0].get("Message", {}).get("Content", "") if choices else ""

            return {"visual_features": features.strip()}

        except TencentCloudSDKException as e:
            logger.warning(f"人物照片分析失败，跳过: {e}")
            return {"visual_features": ""}


# 单例
_hunyuan_client: Optional[HunyuanClient] = None


def get_hunyuan_client() -> HunyuanClient:
    global _hunyuan_client
    if _hunyuan_client is None:
        _hunyuan_client = HunyuanClient()
    return _hunyuan_client
