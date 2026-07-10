"""图片标注服务"""
import io
import os
import logging
from PIL import Image, ImageDraw, ImageFont

logger = logging.getLogger(__name__)


class AnnotationService:
    """在生成的合照图片上叠加文字标注"""

    # 标注配色方案
    COLORS = {
        "scene": {"bg": (50, 50, 100, 170), "border": (100, 100, 200, 200), "text": (255, 255, 255, 255)},
        "technique": {"bg": (30, 80, 30, 180), "border": (80, 150, 80, 220), "text": (255, 255, 255, 255)},
        "character": {"bg": (0, 0, 0, 170), "text": (255, 255, 255, 255), "accent": (255, 215, 0, 255)},
    }

    def __init__(self, font_path: str = None):
        self.font_path = font_path or self._find_chinese_font()
        # 字体大小根据图片尺寸调整
        self._fonts = {}

    def _find_chinese_font(self) -> str:
        """查找系统可用的中文字体"""
        candidates = [
            "/System/Library/Fonts/PingFang.ttc",
            "/System/Library/Fonts/STHeiti Light.ttc",
            "/System/Library/Fonts/Hiragino Sans GB.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        ]
        for path in candidates:
            if os.path.exists(path):
                return path
        return "PingFang.ttc"

    def _get_font(self, size: int) -> ImageFont.FreeTypeFont:
        """获取指定大小的字体（带缓存）"""
        cache_key = (self.font_path, size)
        if cache_key not in self._fonts:
            try:
                self._fonts[cache_key] = ImageFont.truetype(self.font_path, size)
            except Exception:
                self._fonts[cache_key] = ImageFont.load_default()
        return self._fonts[cache_key]

    def annotate(self, image_data: bytes, annotations: dict) -> bytes:
        """在图片上叠加标注信息

        Args:
            image_data: 原始图片二进制数据
            annotations: {
                "characters": [{"role": "爸爸", "position": "后排左二"}, ...],
                "scene": {"people_count": 5, "scene_type": "户外公园", "composition_style": "温馨家庭"},
                "techniques": [{"category": "构图", "name": "三角形构图", "description": "..."}, ...]
            }

        Returns:
            标注后的图片二进制数据 (PNG)
        """
        img = Image.open(io.BytesIO(image_data)).convert("RGBA")
        width, height = img.size

        # 根据图片尺寸计算字体大小
        scale = min(width, height) / 1024.0
        font_title = self._get_font(int(24 * scale))
        font_body = self._get_font(int(18 * scale))
        font_small = self._get_font(int(14 * scale))

        # 创建绘图层
        draw = ImageDraw.Draw(img, "RGBA")

        # 1. 场景信息（左上角）
        scene = annotations.get("scene", {})
        if scene:
            self._draw_scene_info(draw, scene, width, height, font_body)

        # 2. 拍照技巧（右下角）
        techniques = annotations.get("techniques", [])
        if techniques:
            self._draw_techniques(draw, techniques, width, height, font_title, font_small)

        # 3. 人物角色标注（底部信息栏）
        characters = annotations.get("characters", [])
        if characters:
            self._draw_characters(draw, characters, width, height, font_body, font_small)

        # 输出
        output = io.BytesIO()
        img.save(output, format="PNG")
        return output.getvalue()

    def _draw_scene_info(self, draw, scene, width, height, font):
        """左上角场景信息卡片"""
        lines = [
            f"  {scene.get('people_count', '?')}人",
            f"  {scene.get('scene_type', '未知')}",
            f"  {scene.get('composition_style', '自然')}",
        ]

        line_h = font.size + 8
        pad = 10
        box_w = 180
        box_h = len(lines) * line_h + pad * 2

        # 背景
        draw.rectangle([(10, 10), (10 + box_w, 10 + box_h)],
                       fill=self.COLORS["scene"]["bg"],
                       outline=self.COLORS["scene"]["border"], width=1)

        # 文字
        for i, line in enumerate(lines):
            draw.text((10 + pad, 10 + pad + i * line_h), line,
                      fill=self.COLORS["scene"]["text"], font=font)

    def _draw_techniques(self, draw, techniques, width, height, font_title, font_small):
        """右下角拍照技巧横幅"""
        max_lines = min(len(techniques), 4)
        line_h = font_small.size + 6
        pad = 10
        box_w = min(400, width - 30)
        box_h = max_lines * line_h + 30

        box_x = width - box_w - 10
        # 放在角色卡片上方
        box_y = height - box_h - 110

        # 背景
        draw.rectangle([(box_x, box_y), (box_x + box_w, box_y + box_h)],
                       fill=self.COLORS["technique"]["bg"],
                       outline=self.COLORS["technique"]["border"], width=1)

        # 标题
        draw.text((box_x + pad, box_y + 5), " 拍照技巧",
                  fill=(255, 215, 0, 255), font=font_title)

        for i, t in enumerate(techniques[:max_lines]):
            text = f"[{t.get('category', '')}] {t.get('name', '')}"
            if font_small.getlength(text) > box_w - pad * 2:
                text = text[:int((box_w - pad * 2) / font_small.getlength("测"))] + "..."
            draw.text((box_x + pad, box_y + 28 + i * line_h), text,
                      fill=self.COLORS["technique"]["text"], font=font_small)

    def _draw_characters(self, draw, characters, width, height, font_body, font_small):
        """底部角色信息栏"""
        if not characters:
            return

        n = len(characters)
        card_w = min(150, (width - 20) // n - 5)
        card_h = 70
        gap = 4

        total_w = n * card_w + (n - 1) * gap
        x_start = (width - total_w) // 2
        y = height - card_h - 10

        for i, char in enumerate(characters):
            x = x_start + i * (card_w + gap)

            # 背景
            draw.rectangle([(x, y), (x + card_w, y + card_h)],
                           fill=self.COLORS["character"]["bg"])

            # 角色名
            role = char.get("role", "")
            if len(role) > 4:
                role = role[:4]
            role_w = font_body.getlength(role)
            role_x = x + (card_w - role_w) // 2
            draw.text((role_x, y + 8), role,
                      fill=self.COLORS["character"]["text"], font=font_body)

            # 位置
            pos = char.get("position", "")
            if len(pos) > 6:
                pos = pos[:6]
            pos_w = font_small.getlength(pos)
            pos_x = x + (card_w - pos_w) // 2
            draw.text((pos_x, y + 38), pos,
                      fill=self.COLORS["character"]["accent"], font=font_small)
