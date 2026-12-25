#!/usr/bin/env python3
"""患者姓名马赛克工具（帮助文档截图脱敏用）

用法示例：
    python3 scripts/_scratch/redact_patient_names.py --dry-run   # 只输出预览（画框）
    python3 scripts/_scratch/redact_patient_names.py            # 就地改写截图

设计：
  * auto 区域：在一矩形区域内自动检测文字行（深色像素行带）→ 逐行马赛克，
    适合「患者」列这种纯姓名栏（005 医案列表、003/004 待随访列表）。
  * box  区域：手工指定矩形 → 整块马赛克，适合缩略图里的病历照片姓名栏。
"""
import argparse
import os

import numpy as np
from PIL import Image, ImageDraw

SHOT_DIR = "docs/guide/screenshots"
PREVIEW_DIR = ".work/redact_preview"

# ---------------------------------------------------------------- 马赛克实现


def mosaic(im: Image.Image, box, block: int = 16) -> None:
    """把 box=(l,t,r,b) 区域打成马赛克（原地修改）。"""
    l, t, r, b = [int(v) for v in box]
    l, t = max(0, l), max(0, t)
    r, b = min(im.width, r), min(im.height, b)
    if r - l < 2 or b - t < 2:
        return
    region = im.crop((l, t, r, b))
    small = region.resize(
        (max(1, (r - l) // block), max(1, (b - t) // block)), Image.BILINEAR
    )
    im.paste(small.resize((r - l, b - t), Image.NEAREST), (l, t))


def detect_text_lines(im: Image.Image, region, dark: int = 150, min_gap: int = 6):
    """在 region 内检测**黑色**文字行，返回每行的外接矩形列表。

    彩色文字（绿色疾病徐标、红色批注框）会被排除，以免马赛克误伤其他信息。
    @ """
    l, t, r, b = [int(v) for v in region]
    arr = np.asarray(im.convert("RGB").crop((l, t, r, b)), dtype=np.int16)
    r_, g_, b_ = arr[..., 0], arr[..., 1], arr[..., 2]
    gray = 0.299 * r_ + 0.587 * g_ + 0.114 * b_
    mask = gray < dark
    mask &= ~(g_ > r_ + 10)  # 排除绿色（疾病徐标等）
    mask &= ~(r_ > g_ + 30)  # 排除红色（红框/箭头批注）
    rows = mask.any(axis=1)
    bands, start = [], None
    for i, on in enumerate(rows):
        if on and start is None:
            start = i
        elif not on and start is not None:
            bands.append([start, i])
            start = None
    if start is not None:
        bands.append([start, len(rows)])
    # 合并被小间隙拆开的行
    merged = []
    for band in bands:
        if merged and band[0] - merged[-1][1] <= min_gap:
            merged[-1][1] = band[1]
        else:
            merged.append(band)
    boxes = []
    for y0, y1 in merged:
        cols = mask[y0:y1].any(axis=0)
        if not cols.any():
            continue
        xs = np.where(cols)[0]
        boxes.append((l + int(xs[0]), t + y0, l + int(xs[-1]) + 1, t + y1))
    return boxes


# ---------------------------------------------------------------- 各截图配置
#
# auto:  (区域, 允许的最小行高, 允许的最大行高) —— 自动检测文字行
# boxes: 固定矩形，直接马赛克
#
# 说明：
#   005 / 003 / 004 —— 「患者」列，自动检测逐行打码
#   006 / 104 —— 病历照片缩略图里的「姓名」栏
#   008 —— 拍照建案预览大图里的「姓名」栏 + 缩略图

PLAN = {
    "005.png": dict(
        # 表格「患者」列（仅姓名，无其它字段）
        auto=[dict(region=(1200, 800, 1372, 1810), dark=150)],
        boxes=[],
    ),
    "003.png": dict(
        # 待随访医案列表：姓名行为深黑加粗，正文灰字，dark=120 只命中姓名行
        auto=[dict(region=(600, 780, 900, 1650), dark=120)],
        boxes=[],
    ),
    "004.png": dict(
        auto=[dict(region=(600, 760, 900, 1640), dark=120)],
        boxes=[],
    ),
    "006.png": dict(
        auto=[],
        # 病历照片缩略图里的 3 处「姓名」栏
        boxes=[
            (1796, 3376, 1824, 3402),
            (1796, 3481, 1824, 3510),
            (1798, 3590, 1826, 3616),
        ],
        block=6,
    ),
    "104.png": dict(
        auto=[],
        # chat 里上传的病历照片缩略图，3 处「姓名」栏
        boxes=[
            (1204, 367, 1238, 385),
            (1201, 466, 1236, 488),
            (1204, 570, 1241, 587),
        ],
        block=5,
    ),
    "008.png": dict(
        auto=[],
        # 拍照建案页「原始图片」预览大图里的 3 处「姓名」栏
        boxes=[
            (754, 1384, 834, 1420),
            (750, 1650, 830, 1686),
            (752, 1934, 838, 1975),
        ],
        block=12,
    ),
}

PAD = 4  # 自动检测行往外扩的像素


def process(name: str, spec: dict, dry_run: bool, out_dir: str):
    src = os.path.join(SHOT_DIR, name)
    im = Image.open(src).convert("RGB")
    boxes = list(spec.get("boxes", []))

    for item in spec.get("auto", []):
        for bx in detect_text_lines(im, item["region"], dark=item.get("dark", 150)):
            boxes.append(
                (bx[0] - PAD, bx[1] - PAD, bx[2] + PAD, bx[3] + PAD)
            )

    for bx in boxes:
        mosaic(im, bx, block=spec.get("block", 16))

    if dry_run:
        prev = Image.open(src).convert("RGB")
        d = ImageDraw.Draw(prev)
        for bx in boxes:
            d.rectangle(bx, outline=(255, 0, 0), width=4)
        os.makedirs(out_dir, exist_ok=True)
        prev.save(os.path.join(out_dir, name))
    else:
        im.save(src, optimize=True)
    return boxes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--preview-dir", default=PREVIEW_DIR)
    args = ap.parse_args()

    for name, spec in PLAN.items():
        if args.only and args.only != name:
            continue
        boxes = process(name, spec, args.dry_run, args.preview_dir)
        print(f"{name}: {len(boxes)} 个打码块")
        if args.dry_run:
            for bx in boxes:
                print("   ", bx)


if __name__ == "__main__":
    main()
