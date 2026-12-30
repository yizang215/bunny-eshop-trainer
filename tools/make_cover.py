# -*- coding: utf-8 -*-
"""生成《小白兔电商》全能修改器 16:9 博客封面图（1200x675 JPG，深空暖橙现代风格）."""
from __future__ import annotations

import math
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_JPG = r"D:\mygardon\assets\images\bunny-eshop-trainer-cover.jpg"
ICON_PNG = r"D:\mwj\bunny-eshop-trainer\assets\bunny_eshop_trainer_icon.png"


def load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont:
    for path in candidates:
        if os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def main() -> None:
    W, H = 1200, 675
    bg = Image.new("RGBA", (W, H), (15, 18, 28, 255))
    d_bg = ImageDraw.Draw(bg)

    # 柔和深空渐变底色
    for y in range(H):
        t = y / H
        r = int(16 + (28 - 16) * t)
        g = int(18 + (22 - 18) * t)
        b = int(28 + (38 - 28) * t)
        d_bg.line([(0, y), (W, y)], fill=(r, g, b, 255))

    # 背景细网格
    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dg = ImageDraw.Draw(grid)
    step = 48
    for x in range(0, W, step):
        dg.line([(x, 0), (x, H)], fill=(255, 255, 255, 10), width=1)
    for y in range(0, H, step):
        dg.line([(0, y), (W, y)], fill=(255, 255, 255, 10), width=1)
    bg = Image.alpha_composite(bg, grid)

    # 暖橙光晕与青色点缀光晕
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dgl = ImageDraw.Draw(glow)
    dgl.ellipse([690, 40, 1210, 560], fill=(249, 115, 22, 70))
    dgl.ellipse([80, 380, 520, 760], fill=(20, 184, 166, 36))
    dgl.ellipse([480, -120, 920, 260], fill=(251, 146, 60, 38))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=90))
    bg = Image.alpha_composite(bg, glow)

    # 右侧装饰面板（拟态控制台卡片）
    panel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dp = ImageDraw.Draw(panel)
    dp.rounded_rectangle([740, 108, 1126, 568], radius=24, fill=(24, 27, 37, 215), outline=(249, 115, 22, 115), width=2)

    # 装饰圆环
    cx, cy = 933, 286
    for rad, col, w in [(128, (249, 115, 22, 48), 2), (102, (253, 186, 116, 40), 1), (154, (45, 212, 191, 28), 1)]:
        dp.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=col, width=w)
    # 面板内轨道点
    for deg in (25, 130, 215, 310):
        ang = math.radians(deg)
        px = cx + 128 * math.cos(ang)
        py = cy + 128 * math.sin(ang)
        dp.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(253, 186, 116, 220))

    # 合成主图标到面板中央
    if os.path.isfile(ICON_PNG):
        icon = Image.open(ICON_PNG).convert("RGBA").resize((176, 176), Image.Resampling.LANCZOS)
        panel.alpha_composite(icon, (cx - 88, cy - 88))

    # 面板底部三条简约状态条
    bar_colors = [(249, 115, 22, 220), (16, 185, 129, 210), (251, 191, 36, 200)]
    bar_widths = [280, 236, 260]
    for i, (bw, bc) in enumerate(zip(bar_widths, bar_colors)):
        by = 442 + i * 32
        dp.rounded_rectangle([786, by, 1080, by + 12], radius=6, fill=(42, 48, 66, 200))
        dp.rounded_rectangle([786, by, 786 + bw, by + 12], radius=6, fill=bc)

    bg = Image.alpha_composite(bg, panel)

    # 左侧文字（仿宋 / Times New Roman，严守本机字体规范）
    cn_fonts = [
        r"C:\Windows\Fonts\simfang.ttf",
        r"C:\Windows\Fonts\STFANGSO.TTF",
        r"C:\Windows\Fonts\msyh.ttc",
    ]
    en_fonts = [
        r"C:\Windows\Fonts\timesbd.ttf",
        r"C:\Windows\Fonts\times.ttf",
    ]
    f_badge = load_font(en_fonts, 22)
    f_title = load_font(cn_fonts, 66)
    f_sub = load_font(en_fonts, 30)
    f_desc = load_font(cn_fonts, 25)
    f_chip = load_font(cn_fonts, 21)

    dt = ImageDraw.Draw(bg)
    # 顶部标签胶囊
    dt.rounded_rectangle([78, 122, 396, 168], radius=23, fill=(67, 20, 7, 220), outline=(249, 115, 22, 210), width=2)
    dt.text((104, 132), "BUNNY ESHOP · v1.0.0", font=f_badge, fill=(254, 215, 170, 255))

    # 主标题
    dt.text((76, 198), "小白兔电商", font=f_title, fill=(255, 247, 237, 255))
    dt.text((76, 280), "全能修改器", font=f_title, fill=(251, 146, 60, 255))
    dt.text((78, 376), "NVLMaker .nvlsav Bit-Exact Editor", font=f_sub, fill=(156, 163, 175, 255))
    dt.text((78, 428), "离线位精确读写 · SHA256 隔离备份 · 进程锁写", font=f_desc, fill=(226, 232, 240, 255))

    # 底部功能标签
    chips = ["资金与经营", "15 位角色好感", "203 商品槽位", "全局 CG 与成就"]
    x_cur = 78
    for text in chips:
        bbox = dt.textbbox((0, 0), text, font=f_chip)
        tw = bbox[2] - bbox[0]
        cw = tw + 30
        dt.rounded_rectangle([x_cur, 498, x_cur + cw, 544], radius=10, fill=(30, 34, 48, 220), outline=(59, 66, 87, 255), width=1)
        dt.text((x_cur + 15, 509), text, font=f_chip, fill=(253, 186, 116, 255))
        x_cur += cw + 14

    # 底部细强调线
    dt.rectangle([0, H - 6, W, H], fill=(249, 115, 22, 255))

    os.makedirs(os.path.dirname(OUT_JPG), exist_ok=True)
    bg.convert("RGB").save(OUT_JPG, format="JPEG", quality=92, optimize=True)
    print(f"Saved cover: {OUT_JPG} ({os.path.getsize(OUT_JPG)} bytes)")


if __name__ == "__main__":
    main()
