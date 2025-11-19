#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批量把 uploads 目录下所有图片压到 500 KB 以内
python compress_uploads.py
"""
import os
import sys
from pathlib import Path
from PIL import Image

TARGET_KB = 200                # 目标大小
MAX_LONG_SIDE = 800            # 最终保底分辨率
QUALITY_STEPS = [85, 75, 65]   # 先逐步降质量
SUFFIXES = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp'}

def human_size(b):
    return f"{b / 1024 / 1024:.2f} MB" if b > 1024 * 1024 else f"{b / 1024:.2f} KB"

def compress_one(path: Path):
    """压缩单个文件，原地覆盖"""
    old_size = path.stat().st_size
    if old_size <= TARGET_KB * 1024:
        return 0, 0

    try:
        im = Image.open(path).convert('RGB')
    except Exception as e:
        print(f"[SKIP] 无法读取 {path} : {e}")
        return 0, 0

    # 先质量压缩
    for q in QUALITY_STEPS:
        tmp_path = path.with_suffix('.tmp.jpg')
        im.save(tmp_path, format='JPEG', quality=q, optimize=True)
        if tmp_path.stat().st_size <= TARGET_KB * 1024:
            tmp_path.replace(path)
            new_size = path.stat().st_size
            return old_size, new_size

    # 质量不够，再降分辨率
    ratio = 0.9
    while True:
        w, h = im.size
        new_im = im.resize((int(w * ratio), int(h * ratio)), Image.LANCZOS)
        tmp_path = path.with_suffix('.tmp.jpg')
        new_im.save(tmp_path, format='JPEG', quality=75, optimize=True)
        if tmp_path.stat().st_size <= TARGET_KB * 1024:
            tmp_path.replace(path)
            new_size = path.stat().st_size
            return old_size, new_size
        if max(new_im.size) < MAX_LONG_SIDE:
            break
        ratio *= 0.9

    # 最终保底分辨率
    w, h = new_im.size
    if max(w, h) > MAX_LONG_SIDE:
        if w >= h:
            new_w, new_h = MAX_LONG_SIDE, int(h * MAX_LONG_SIDE / w)
        else:
            new_h, new_w = MAX_LONG_SIDE, int(w * MAX_LONG_SIDE / h)
        new_im = new_im.resize((new_w, new_h), Image.LANCZOS)

    new_im.save(tmp_path, format='JPEG', quality=70, optimize=True)
    tmp_path.replace(path)
    new_size = path.stat().st_size
    return old_size, new_size

def main():
    upload_dir = Path('uploads').resolve()
    if not upload_dir.exists():
        print("未找到 uploads 目录，请把脚本放到项目根目录！")
        sys.exit(1)

    img_list = [p for p in upload_dir.rglob('*') if p.suffix.lower() in SUFFIXES]
    total = len(img_list)
    if total == 0:
        print("目录下没有找到可压缩的图片")
        return

    saved_all = 0
    for idx, img_path in enumerate(img_list, 1):
        old, new = compress_one(img_path)
        if old:
            saved = old - new
            saved_all += saved
            print(f"[{idx:>4}/{total}] {img_path.name}  "
                  f"{human_size(old)} → {human_size(new)}  节省 {human_size(saved)}")
        else:
            print(f"[{idx:>4}/{total}] {img_path.name}  已满足条件，跳过")

    print("\n===== 全部完成 =====")
    print(f"累计节省空间 {human_size(saved_all)}")

if __name__ == '__main__':
    upload_dir = Path('uploads').resolve()
    if not upload_dir.exists():
        print("未找到 uploads 目录，请把脚本放到项目根目录！")
        sys.exit(1)

    img_list = [p for p in upload_dir.rglob('*') if p.suffix.lower() in SUFFIXES]
    if not img_list:
        print("目录下没有找到可压缩的图片")
        sys.exit(0)

    # 单进程
    # main(img_list)

    # 多进程——推荐 12~14，这里示范 12
    from multiprocessing import Pool
    with Pool(8) as pool:
        # compress_one 只接收一个参数，直接 map
        pool.map(compress_one, img_list)

    print("\n===== 全部完成 =====")