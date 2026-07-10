"""知识库匹配服务"""
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# 场景类型关键词映射
SCENE_PATTERNS = {
    "family_photo": ["家庭", "家人", "全家福", "一家", "团圆", "亲子", "父母", "孩子", "爸妈", "爷", "奶"],
    "graduation": ["毕业", "同学", "学士服", "校园", "班级", "老师", "学校"],
    "team_photo": ["公司", "团队", "同事", "部门", "合影", "集体", "单位", "员工"],
    "wedding": ["婚礼", "婚纱", "新人", "结婚", "婚庆", "新郎", "新娘"],
    "travel": ["旅行", "旅游", "景点", "出游", "打卡", "游玩", "度假"],
    "birthday": ["生日", "派对", "party", "庆祝", "蛋糕", "寿星"],
    "festival": ["春节", "中秋", "过年", "节日", "团聚", "元旦", "国庆", "圣诞"],
    "friends": ["朋友", "闺蜜", "兄弟", "发小", "聚会", "哥们", "姐妹"],
}


class KnowledgeService:
    def __init__(self):
        self._techniques: list[dict] = []

    def load_all(self):
        """加载知识库"""
        from app.knowledge_base.loader import load_all
        self._techniques = load_all()
        logger.info(f"知识库加载完成，共 {len(self._techniques)} 条技巧")

    def detect_scene(self, description: str) -> str:
        """从描述中识别场景类型"""
        for scene_key, keywords in SCENE_PATTERNS.items():
            if any(kw in description for kw in keywords):
                # 返回中文场景名
                scene_names = {
                    "family_photo": "家庭合影",
                    "graduation": "毕业照",
                    "team_photo": "团队合影",
                    "wedding": "婚礼合影",
                    "travel": "旅行合影",
                    "birthday": "生日聚会",
                    "festival": "节日团聚",
                    "friends": "朋友聚会",
                }
                return scene_names.get(scene_key, "通用合影")
        return "通用合影"

    def match(self, user_input: dict) -> list[dict]:
        """匹配拍照技巧

        Args:
            user_input: 包含 description, people_count, scene_type 等字段

        Returns:
            匹配到的技巧列表（按匹配度排序，最多8条）
        """
        if not self._techniques:
            self.load_all()

        description = user_input.get("description", "")
        people_count = user_input.get("people_count", 5)
        scene_type = self._get_scene_key(user_input.get("scene_type", ""))

        scored = []

        for technique in self._techniques:
            score = 0

            # 1. 关键词匹配
            for kw in technique.get("keywords", []):
                if kw in description:
                    score += 2

            # 2. 场景类型匹配
            if scene_type in technique.get("applicable_scenarios", []):
                score += 5

            # 3. 人数范围检查
            p_range = technique.get("people_range", [1, 100])
            if p_range[0] <= people_count <= p_range[1]:
                score += 3

            # 4. 优先级加分
            score += technique.get("priority", 5) * 0.5

            if score > 0:
                scored.append((technique, score))

        # 按匹配度排序
        scored.sort(key=lambda x: x[1], reverse=True)

        # 每个分类最多取2条，总共不超过8条
        result = []
        category_count = {}
        for technique, score in scored:
            cat = technique.get("category", "")
            if category_count.get(cat, 0) < 2:
                result.append(technique)
                category_count[cat] = category_count.get(cat, 0) + 1
            if len(result) >= 8:
                break

        logger.info(f"知识库匹配: 场景={scene_type}, 人数={people_count}, 匹配{len(result)}条技巧")
        return result

    def _get_scene_key(self, scene_name: str) -> str:
        """中文场景名 -> 场景key"""
        mapping = {
            "家庭合影": "family_photo",
            "毕业照": "graduation",
            "团队合影": "team_photo",
            "婚礼合影": "wedding",
            "旅行合影": "travel",
            "生日聚会": "birthday",
            "节日团聚": "festival",
            "朋友聚会": "friends",
        }
        return mapping.get(scene_name, "family_photo")

    def get_random_tip(self) -> Optional[dict]:
        """获取随机拍照小贴士"""
        from app.knowledge_base.loader import get_random_tip
        return get_random_tip()

    def get_categories(self) -> list[dict]:
        """获取所有技巧分类"""
        from app.knowledge_base.loader import get_categories
        return get_categories()


# 单例
_knowledge_service: Optional[KnowledgeService] = None


def get_knowledge_service() -> KnowledgeService:
    global _knowledge_service
    if _knowledge_service is None:
        _knowledge_service = KnowledgeService()
        _knowledge_service.load_all()
    return _knowledge_service
