"""联网搜索增强服务（后续迭代实现）"""
import logging

logger = logging.getLogger(__name__)


class SearchService:
    """联网搜索拍照技巧补充（当前为占位实现）

    后续迭代计划：
    - 接入搜索引擎API（如百度/Google Custom Search）
    - 在复杂场景（>10人、专业场景）时自动搜索补充技巧
    - 搜索结果缓存避免重复请求
    """

    def is_complex_scene(self, user_input: dict) -> bool:
        """判断是否为复杂场景"""
        people_count = user_input.get("people_count", 0)
        description = user_input.get("description", "")

        # 人数多或包含专业场景关键词
        complex_keywords = ["大型", "专业", "商业", "广告", "杂志"]
        return people_count > 10 or any(kw in description for kw in complex_keywords)

    async def search_techniques(self, user_input: dict) -> list[dict]:
        """联网搜索补充拍照技巧（暂不实现）"""
        if not self.is_complex_scene(user_input):
            return []
        logger.info("复杂场景触发，联网搜索暂未实现，使用本地知识库")
        return []
