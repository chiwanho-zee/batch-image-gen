#!/usr/bin/env python3
"""
插画批量生成脚本
支持图生图、去白底、DPI 计算、尺寸调整
"""

import argparse
import os
import sys
import base64
import io
import queue
from pathlib import Path
import requests
import numpy as np
from PIL import Image


# 从环境变量读取 API 配置
# IMAGE_API_KEY: OpenAI API Key（必填）
# IMAGE_API_ENDPOINT: API 端点，默认 OpenAI 官方；兼容其它 OpenAI 协议服务时可覆盖
API_ENDPOINT = os.getenv("IMAGE_API_ENDPOINT", "https://api.openai.com/v1")
API_KEY = os.getenv("IMAGE_API_KEY")

if not API_KEY:
    print("错误: 请设置环境变量 IMAGE_API_KEY（OpenAI API Key）")
    sys.exit(1)


def check_and_compress_ref(ref_path, max_size_mb=5, max_px=1024):
    """检查参考图大小，若超过限制则压缩"""
    file_size_mb = os.path.getsize(ref_path) / (1024 * 1024)

    if file_size_mb <= max_size_mb:
        print(f"✓ 参考图大小 {file_size_mb:.2f}MB，无需压缩")
        return ref_path

    print(f"⚠ 参考图 {file_size_mb:.2f}MB 超过限制，正在压缩...")

    img = Image.open(ref_path)
    img.thumbnail((max_px, max_px), Image.LANCZOS)

    compressed_path = "/tmp/ref_compressed.png"
    img.save(compressed_path, "PNG", optimize=True)

    compressed_size_mb = os.path.getsize(compressed_path) / (1024 * 1024)
    print(f"✓ 压缩完成，新大小 {compressed_size_mb:.2f}MB")

    return compressed_path


def mm_to_pixels(width_mm, height_mm, dpi=300):
    """将毫米尺寸转换为像素（300 DPI）"""
    width_px = round(width_mm / 25.4 * dpi)
    height_px = round(height_mm / 25.4 * dpi)
    return width_px, height_px


def select_api_size(width_px, height_px):
    """根据宽高比选择 API 支持的尺寸"""
    if width_px == height_px:
        return "1024x1024"
    elif width_px < height_px:
        return "1024x1536"
    else:
        return "1536x1024"


def generate_with_gpt_image(ref_img_path, prompt, size_px):
    """使用 gpt-image-1 进行图生图"""
    api_size = select_api_size(size_px[0], size_px[1])

    with open(ref_img_path, "rb") as f:
        try:
            response = requests.post(
                f"{API_ENDPOINT}/images/edits",
                headers={"Authorization": f"Bearer {API_KEY}"},
                files={"image": ("ref.png", f, "image/png")},
                data={
                    "model": "gpt-image-1",
                    "prompt": prompt,
                    "size": api_size
                },
                timeout=240
            )

            result = response.json()

            if "data" not in result:
                error_msg = result.get("error", {}).get("message", str(result))
                raise Exception(error_msg)

            # 解码 base64 图片
            img_data = base64.b64decode(result["data"][0]["b64_json"])
            img = Image.open(io.BytesIO(img_data))
            return img

        except Exception as e:
            raise Exception(f"gpt-image-1 生成失败: {str(e)}")


def generate_with_dalle(prompt, size_px):
    """使用 dall-e-3 进行文生图（备用）"""
    # dall-e-3 仅支持固定尺寸：1024x1024 / 1024x1792 / 1792x1024
    w, h = size_px
    if w == h:
        api_size = "1024x1024"
    elif w < h:
        api_size = "1024x1792"
    else:
        api_size = "1792x1024"

    try:
        response = requests.post(
            f"{API_ENDPOINT}/images/generations",
            headers={"Authorization": f"Bearer {API_KEY}"},
            json={
                "model": "dall-e-3",
                "prompt": prompt,
                "size": api_size,
                "response_format": "b64_json"
            },
            timeout=240
        )

        result = response.json()

        if "data" not in result:
            error_msg = result.get("error", {}).get("message", str(result))
            raise Exception(error_msg)

        # 解码 base64 图片
        img_data = base64.b64decode(result["data"][0]["b64_json"])
        img = Image.open(io.BytesIO(img_data))
        return img

    except Exception as e:
        raise Exception(f"dall-e-3 生成失败: {str(e)}")


def remove_white_background(img, tolerance=25):
    """使用 flood-fill 算法去除白色背景"""
    data = np.array(img.convert("RGBA"))
    r, g, b = data[:,:,0], data[:,:,1], data[:,:,2]

    # 识别白色区域
    white = (r > 255-tolerance) & (g > 255-tolerance) & (b > 255-tolerance)

    H, W = white.shape
    visited = np.zeros((H, W), dtype=bool)
    q = queue.Queue()

    # 从四个角开始 flood-fill
    for cx, cy in [(0, 0), (W-1, 0), (0, H-1), (W-1, H-1)]:
        if white[cy, cx] and not visited[cy, cx]:
            q.put((cx, cy))
            visited[cy, cx] = True

    # BFS 遍历连通的白色区域
    while not q.empty():
        x, y = q.get()
        for nx, ny in [(x-1, y), (x+1, y), (x, y-1), (x, y+1)]:
            if 0 <= nx < W and 0 <= ny < H and not visited[ny, nx] and white[ny, nx]:
                visited[ny, nx] = True
                q.put((nx, ny))

    # 将连通白色区域设为透明
    data[visited, 3] = 0

    return Image.fromarray(data)


def post_process(img, target_size, output_format):
    """后处理：去白底（PNG）或转 RGB（JPG），并调整尺寸"""
    if output_format == "png":
        img = remove_white_background(img)
    else:
        img = img.convert("RGB")

    # 调整到目标尺寸
    img = img.resize(target_size, Image.LANCZOS)

    return img


def main():
    parser = argparse.ArgumentParser(description='插画批量生成脚本')

    # 参考图检查模式
    parser.add_argument('--check-ref', help='仅检查并压缩参考图')

    # 批量生成参数
    parser.add_argument('--ref-image', help='风格参考图路径')
    parser.add_argument('--prompts', nargs='+', help='提示词列表')
    parser.add_argument('--names', nargs='+', help='文件名列表')
    parser.add_argument('--output-dir', default='./output', help='输出目录')
    parser.add_argument('--size-mm', help='输出尺寸（格式：宽x高，单位 mm）')
    parser.add_argument('--format', default='jpg', choices=['png', 'jpg'], help='输出格式')
    parser.add_argument('--model', default='gpt-image-1',
                        choices=['gpt-image-1', 'dall-e-3'], help='生成模型')

    args = parser.parse_args()

    # 模式一：仅检查参考图
    if args.check_ref:
        compressed_path = check_and_compress_ref(args.check_ref)
        print(f"输出路径: {compressed_path}")
        return

    # 模式二：批量生成
    if not all([args.ref_image, args.prompts, args.names, args.size_mm]):
        parser.error("批量生成模式需要提供: --ref-image, --prompts, --names, --size-mm")

    # 解析尺寸
    try:
        width_mm, height_mm = map(float, args.size_mm.replace('mm', '').split('x'))
        target_size = mm_to_pixels(width_mm, height_mm)
        print(f"✓ 目标尺寸: {width_mm}x{height_mm}mm = {target_size[0]}x{target_size[1]}px (300 DPI)")
    except:
        print(f"✗ 尺寸格式错误，应为: 宽x高mm (如 55x72mm)")
        sys.exit(1)

    # 检查参考图
    ref_image = check_and_compress_ref(args.ref_image)

    # 创建输出目录
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # 批量生成
    results = []
    for idx, (name, prompt) in enumerate(zip(args.names, args.prompts), start=1):
        try:
            print(f"\n[{idx}/{len(args.prompts)}] 正在生成: {name}")
            print(f"  提示词: {prompt[:80]}...")

            # 生成图片
            if args.model == "gpt-image-1":
                img = generate_with_gpt_image(ref_image, prompt, target_size)
            else:
                img = generate_with_dalle(prompt, target_size)

            # 后处理
            img = post_process(img, target_size, args.format)

            # 保存
            output_path = output_dir / f"{name}.{args.format}"
            if args.format == "png":
                img.save(output_path, "PNG")
            else:
                img.save(output_path, "JPEG", quality=95)

            results.append({
                "name": name,
                "status": "success",
                "path": str(output_path)
            })
            print(f"  ✓ 成功: {output_path}")

        except Exception as e:
            results.append({
                "name": name,
                "status": "failed",
                "error": str(e)
            })
            print(f"  ✗ 失败: {e}")

    # 输出统计
    success_count = sum(1 for r in results if r["status"] == "success")
    print(f"\n{'='*60}")
    print(f"完成: {success_count}/{len(args.prompts)} 张插画生成成功")
    print(f"输出目录: {output_dir.absolute()}")

    # 输出失败列表
    failed = [r for r in results if r["status"] != "success"]
    if failed:
        print(f"\n失败列表:")
        for r in failed:
            print(f"  - {r['name']}: {r['error']}")
        sys.exit(1)

    sys.exit(0)


if __name__ == "__main__":
    main()
