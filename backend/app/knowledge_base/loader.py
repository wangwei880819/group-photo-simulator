"""知识库加载器"""
import json
import os
from typing import Optional

# 知识库文件列表
KNOWLEDGE_FILES = [
    "composition.json",
    "positioning.json",
    "posing.json",
    "lighting.json",
    "clothing.json",
    "angle.json",
]

# 全局知识库缓存
_knowledge_cache: Optional[list[dict]] = None


def _get_kb_dir() -> str:
    return os.path.dirname(os.path.abspath(__file__))


def load_all() -> list[dict]:
    """加载全部知识库条目，返回扁平化的技巧列表"""
    global _knowledge_cache
    if _knowledge_cache is not None:
        return _knowledge_cache

    kb_dir = _get_kb_dir()
    all_items = []

    for filename in KNOWLEDGE_FILES:
        filepath = os.path.join(kb_dir, filename)
        if not os.path.exists(filepath):
            continue
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        category = data["category"]
        category_name = data["name"]

        for item in data.get("items", []):
            item["category"] = category
            item["category_name"] = category_name
            all_items.append(item)

    _knowledge_cache = all_items
    return all_items


def get_by_id(item_id: str) -> Optional[dict]:
    """根据ID获取单个技巧"""
    items = load_all()
    for item in items:
        if item["id"] == item_id:
            return item
    return None


def get_by_category(category: str) -> list[dict]:
    """根据分类获取技巧列表"""
    items = load_all()
    return [item for item in items if item["category"] == category]


def get_categories() -> list[dict]:
    """获取所有分类概要"""
    kb_dir = _get_kb_dir()
    categories = []
    for filename in KNOWLEDGE_FILES:
        filepath = os.path.join(kb_dir, filename)
        if not os.path.exists(filepath):
            continue
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        categories.append({
            "category": data["category"],
            "name": data["name"],
            "description": data["description"],
            "item_count": len(data.get("items", [])),
        })
    return categories


def get_random_tip() -> Optional[dict]:
    """随机获取一条拍照小贴士"""
    import random
    items = load_all()
    if not items:
        return None
    item = random.choice(items)
    return {
        "id": item["id"],
        "category": item.get("category_name", item["category"]),
        "tip": f"【{item['name']}】{item['description']}",
    }
