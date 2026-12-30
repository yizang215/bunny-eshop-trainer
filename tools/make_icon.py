# -*- coding: utf-8 -*-
"""生成定制深空暖橙胡萝卜兔耳图标（透明图层 alpha 合成）."""
from __future__ import annotations

import os
from PIL import Image, ImageDraw, ImageFilter

OUT_ICO = r"D:\mwj\bunny-eshop-trainer\bunny_eshop_trainer.ico"
OUT_PNG = r"D:\mwj\bunny-eshop-trainer\assets\bunny_eshop_trainer_icon.png"


def draw_icon(size: int = 512) -> Image.Image:
    base = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    cx = cy = size / 2.0

    # 深空圆角底座 + 暖橙描边
    pad = size * 0.04
    d.rounded_rectangle(
        [pad, pad, size - pad, size - pad],
        radius=size * 0.21,
        fill=(22, 24, 34, 255),
        outline=(249, 115, 22, 235),
        width=max(2, int(size * 0.024)),
    )

    # 柔和暖橙辉光层
    glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow)
    dg.ellipse([cx - size * 0.34, cy - size * 0.30, cx + size * 0.34, cy + size * 0.36], fill=(249, 115, 22, 72))
    dg.ellipse([cx - size * 0.22, cy - size * 0.16, cx + size * 0.22, cy + size * 0.26], fill=(253, 186, 116, 88))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=size * 0.055))
    base = Image.alpha_composite(base, glow)

    # 兔耳 + 购物袋（简洁几何矢量风）
    fg = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    df = ImageDraw.Draw(fg)

    # 左兔耳
    df.rounded_rectangle([size * 0.31, size * 0.12, size * 0.43, size * 0.42], radius=size * 0.06, fill=(255, 247, 237, 255))
    df.rounded_rectangle([size * 0.34, size * 0.17, size * 0.40, size * 0.39], radius=size * 0.03, fill=(251, 146, 60, 220))
    # 右兔耳
    df.rounded_rectangle([size * 0.57, size * 0.12, size * 0.69, size * 0.42], radius=size * 0.06, fill=(255, 247, 237, 255))
    df.rounded_rectangle([size * 0.60, size * 0.17, size * 0.66, size * 0.39], radius=size * 0.03, fill=(251, 146, 60, 220))

    # 购物袋提手
    df.arc([size * 0.37, size * 0.30, size * 0.63, size * 0.54], start=180, end=360, fill=(253, 186, 116, 255), width=max(2, int(size * 0.032)))

    # 电商购物袋主体（暖白与橘金撞色）
    df.rounded_rectangle(
        [size * 0.22, size * 0.40, size * 0.78, size * 0.84],
        radius=size * 0.08,
        fill=(255, 247, 237, 255),
        outline=(234, 88, 12, 255),
        width=max(2, int(size * 0.022)),
    )
    # 袋面胡萝卜标志
    df.polygon(
        [(size * 0.44, size * 0.56), (size * 0.58, size * 0.56), (size * 0.50, size * 0.77)],
        fill=(249, 115, 22, 255),
    )
    df.polygon(
        [(size * 0.51, size * 0.56), (size * 0.47, size * 0.47), (size * 0.51, size * 0.50)],
        fill=(16, 185, 129, 255),
    )
    df.polygon(
        [(size * 0.51, size * 0.56), (size * 0.56, size * 0.48), (size * 0.52, size * 0.51)],
        fill=(52, 211, 153, 255),
    )
    # 袋面眼睛（可爱小白兔表情点缀）
    for ex in (0.34, 0.66):
        er = size * 0.026
        df.ellipse([size * ex - er, size * 0.60 - er, size * ex + er, size * 0.60 + er], fill=(30, 34, 48, 255))

    base = Image.alpha_composite(base, fg)
    return base


def main() -> None:
    os.makedirs(os.path.dirname(OUT_PNG), exist_ok=True)
    img = draw_icon(512)
    img.save(OUT_PNG, format="PNG")
    img.save(
        OUT_ICO,
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    print(f"Saved icon: {OUT_ICO} ({os.path.getsize(OUT_ICO)} bytes)")
    print(f"Saved png:  {OUT_PNG} ({os.path.getsize(OUT_PNG)} bytes)")


if __name__ == "__main__":
    main()
