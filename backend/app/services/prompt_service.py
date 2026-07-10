"""Prompt 优化服务"""
import json
import logging
from typing import Optional

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """你是一位专业的照相构图师和AI图像生成Prompt工程师。

你的任务是将用户的合照需求转化为高质量的AI生图提示词(Prompt)。

## 输出格式
请严格按照以下JSON格式输出，不要添加markdown代码块标记：

{
  "image_prompt": "详细的图像生成提示词，英文为主，融入场景环境、人物特征、服装、姿势、光线、构图等元素",
  "image_prompt_cn": "中文版提示词",
  "negative_prompt": "需要排除的元素（如多人头、变形肢体、模糊脸等）",
  "techniques_used": [
    {
      "category": "构图",
      "name": "技巧名称",
      "explanation": "为什么使用这个技巧"
    }
  ],
  "character_positions": [
    {
      "role": "角色名",
      "position": "前排左一/后排中等",
      "visual_description": "在画面中的视觉描述"
    }
  ]
}

## Prompt编写规范
1. 主题明确：第一句话概括画面主题和情感基调
2. 人物详细：每个人物的外观特征(年龄、发型、服装、姿势、表情)
3. 构图清晰：明确说明人物的空间排列方式
4. 光线氛围：描述光线方向、强度和氛围感
5. 场景环境：详细的场景背景描述
6. 风格质量：指定图片风格和质量关键词，如 high quality, photorealistic, 8k
7. 画面比例：说明最终画面的宽高比和视觉重心

## 合照技巧要求
- 人物位置必须按照"前排XX+后排XX"的格式明确排列
- 根据人数选择合适的构图方式
- 注意人物之间的间距和互动关系
- 光线要统一，避免出现人物阴影不一致
- 确保每个人物的面部清晰可见

## 重要的负面提示词
对于多人合照，negative_prompt中必须包含：
- 多人头的畸形融合 (merged faces, conjoined people)
- 肢体变形 (deformed limbs, extra limbs)
- 模糊不清的面部 (blurry faces, distorted faces)
- 人数错误 (wrong number of people, missing person)

请直接输出JSON，不要有其他额外内容。"""


class PromptService:
    def __init__(self):
        self._client = None

    def _get_client(self):
        if self._client is None:
            from app.core.tencent_hunyuan import get_hunyuan_client
            self._client = get_hunyuan_client()
        return self._client

    async def optimize(self, user_input: dict, techniques: list[dict]) -> dict:
        """优化用户的拍照需求为生图Prompt

        Args:
            user_input: 用户输入，包含 description, characters, people_count, style 等
            techniques: 匹配到的拍照技巧列表

        Returns:
            优化后的结构化prompt dict:
            {
                "image_prompt": str,
                "image_prompt_cn": str,
                "negative_prompt": str,
                "techniques_used": [...],
                "character_positions": [...]
            }
        """
        client = self._get_client()
        user_prompt = self._build_user_prompt(user_input, techniques)

        try:
            response = client.chat(
                system_prompt=SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.7,
                max_tokens=4096,
            )

            # 尝试解析JSON
            result = self._parse_response(response, techniques)
            logger.info(f"Prompt优化完成，生图Prompt长度: {len(result.get('image_prompt', ''))}")
            return result

        except json.JSONDecodeError as e:
            logger.warning(f"混元返回的JSON解析失败: {e}，使用降级方案")
            return self._fallback_prompt(user_input, techniques)

        except Exception as e:
            logger.error(f"Prompt优化失败: {e}")
            return self._fallback_prompt(user_input, techniques)

    def _build_user_prompt(self, user_input: dict, techniques: list[dict]) -> str:
        """构建用户提示词"""
        parts = []

        parts.append(f"【用户需求】{user_input.get('description', '')}")
        parts.append(f"【人数】{user_input.get('people_count', '待定')}人")
        parts.append(f"【场景类型】{user_input.get('scene_type', '通用')}")
        parts.append(f"【风格倾向】{user_input.get('style', '自然温馨')}")
        parts.append(f"【画面比例】{user_input.get('resolution', '1024:1024')}")

        # 人物详情
        characters = user_input.get("characters", [])
        if characters:
            parts.append("【人物信息】")
            for i, char in enumerate(characters):
                detail = f"  {i + 1}. 角色: {char.get('role', '未知')}"
                if char.get("visual_features"):
                    detail += f", AI照片分析: {char['visual_features']}"
                if char.get("description"):
                    detail += f", 用户描述: {char['description']}"
                parts.append(detail)

        # 推荐拍照技巧
        if techniques:
            parts.append("【推荐拍照技巧】请将以下技巧融入生成提示词:")
            for t in techniques:
                cat_name = t.get("category_name", t.get("category", ""))
                name = t.get("name", "")
                snippet = t.get("prompt_snippet", "")
                parts.append(f"  - [{cat_name}] {name}: {snippet}")

        # 场景参考图
        if user_input.get("has_scene_image"):
            parts.append("【场景参考】用户提供了场景参考图，请尽量保持类似的场景风格和色调")
            parts.append("【重要】请使用图生图模式中已包含的参考图信息，生成对应风格的合照")

        return "\n".join(parts)

    def _parse_response(self, response: str, techniques: list[dict]) -> dict:
        """解析模型返回的JSON"""
        # 清理可能的markdown代码块标记
        text = response.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            lines = [l for l in lines if not l.startswith("```")]
            text = "\n".join(lines)

        result = json.loads(text)

        # 如果模型没有返回techniques_used，使用知识库匹配的结果
        if not result.get("techniques_used"):
            result["techniques_used"] = [
                {
                    "category": t.get("category_name", t.get("category", "")),
                    "name": t.get("name", ""),
                    "explanation": t.get("description", ""),
                }
                for t in techniques[:6]
            ]

        return result

    def _fallback_prompt(self, user_input: dict, techniques: list[dict]) -> dict:
        """降级方案：直接拼接prompt"""
        description = user_input.get("description", "")
        people_count = user_input.get("people_count", 5)
        characters = user_input.get("characters", [])
        style = user_input.get("style", "温馨")
        scene_type = user_input.get("scene_type", "户外")

        # 构建人物描述
        char_descs = []
        positions = []
        for i, char in enumerate(characters):
            role = char.get("role", f"人物{i + 1}")
            desc = char.get("visual_features") or char.get("description", "")
            if desc:
                char_descs.append(f"{role}（{desc}）")
            else:
                char_descs.append(role)

            # 估算位置
            pos_names = ["前排左一", "前排左二", "前排中", "前排右二", "前排右一",
                         "后排左一", "后排左二", "后排中", "后排右二", "后排右一"]
            pos = pos_names[i] if i < len(pos_names) else f"位置{i + 1}"
            positions.append({"role": role, "position": pos, "visual_description": ""})

        # 构建技巧说明
        techniques_used = [
            {
                "category": t.get("category_name", t.get("category", "")),
                "name": t.get("name", ""),
                "explanation": t.get("description", ""),
            }
            for t in techniques[:6]
        ]

        # 构建image_prompt
        prompt_parts = [
            f"A group photo of {people_count} people",
            f"including {', '.join(char_descs)}",
            f"in a {scene_type} setting",
            f"with {style} atmosphere",
        ]

        # 加入技巧
        if techniques:
            snippets = [t.get("prompt_snippet", "") for t in techniques[:3] if t.get("prompt_snippet")]
            prompt_parts.extend(snippets)

        prompt_parts.extend([
            "high quality, photorealistic, natural lighting",
            "clear facial features for every person, no face distortion",
            "professional group photography, sharp focus"
        ])

        image_prompt = ", ".join(prompt_parts)

        return {
            "image_prompt": image_prompt,
            "image_prompt_cn": f"{people_count}人{scene_type}{style}合照",
            "negative_prompt": "merged faces, deformed limbs, blurry faces, extra limbs, wrong number of people, distorted, ugly, bad anatomy",
            "techniques_used": techniques_used,
            "character_positions": positions,
        }
