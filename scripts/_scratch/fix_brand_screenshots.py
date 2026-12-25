#!/usr/bin/env python3
"""把 docs/guide/screenshots 桌面截图标题栏中的「ClawDao 龙虾岛」替换为「亿检智能体」。
仅重绘标题栏文字区域，其余像素不动。用法: python3 scripts/_scratch/fix_brand_screenshots.py
"""
import glob
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_PATH = '/System/Library/Fonts/Hiragino Sans GB.ttc'
NEW_TEXT = '亿检智能体'
BG = (248, 249, 251)


def pick_font():
    # 选 Hiragino Sans GB W6（黑体、字重偏粗，接近原标题栏字重）
    for idx in range(4):
        try:
            f = ImageFont.truetype(FONT_PATH, 26, index=idx)
        except Exception:
            break
        name = ' '.join(f.getname())
        if 'W6' in name:
            return idx
    return 0


def main():
    idx = pick_font()
    print('font index', idx, ImageFont.truetype(FONT_PATH, 26, index=idx).getname())
    for path in sorted(glob.glob('docs/guide/screenshots/*.png')):
        im = Image.open(path).convert('RGB')
        a = np.asarray(im.crop((150, 5, 900, 60)))
        mask = a.sum(axis=2) < 450
        ys, xs = np.nonzero(mask)
        if len(xs) == 0:
            print('skip (no titlebar text)', path)
            continue
        x0, x1 = xs.min() + 150, xs.max() + 150
        y0, y1 = ys.min() + 5, ys.max() + 5
        if not (160 <= x0 <= 180 and 340 <= x1 <= 380 and 15 <= y0 <= 25 and y1 <= 50):
            print('skip (unexpected bbox)', path, x0, x1, y0, y1)
            continue
        dark = a[mask & (a.sum(axis=2) < 300)]
        color = tuple(int(v) for v in np.median(dark, axis=0)) if len(dark) else (87, 87, 88)
        target_h = y1 - y0 + 1
        size = 26
        for _ in range(12):
            font = ImageFont.truetype(FONT_PATH, size, index=idx)
            bb = font.getbbox(NEW_TEXT)
            h = bb[3] - bb[1]
            if h == target_h:
                break
            size += 1 if h < target_h else -1
        font = ImageFont.truetype(FONT_PATH, size, index=idx)
        bb = font.getbbox(NEW_TEXT)
        d = ImageDraw.Draw(im)
        d.rectangle((x0 - 6, y0 - 8, x1 + 40, y1 + 8), fill=BG)
        d.text((x0 - bb[0], y0 - bb[1]), NEW_TEXT, font=font, fill=color)
        im.save(path)
        print('fixed', path, 'size', size, 'color', color)


if __name__ == '__main__':
    main()