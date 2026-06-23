# 图像生成 API 使用说明（OpenAI）

使用 OpenAI 官方图像 API。需设置环境变量：

- `IMAGE_API_KEY`：OpenAI API Key（必填）
- `IMAGE_API_ENDPOINT`：API 端点，默认 `https://api.openai.com/v1`（兼容其它 OpenAI 协议服务时可覆盖）

认证方式：HTTP 头 `Authorization: Bearer <API_KEY>`。

## 支持的图像生成模型

### 1. gpt-image-1（推荐，图生图）

**特点**：
- 支持图生图（image editing），风格还原效果好
- 基于参考图进行风格迁移
- 适合需要保持一致风格的批量插画生成

**API 端点**: `/images/edits`

**支持的尺寸**:
- `1024x1024` (正方形)
- `1024x1536` (竖版)
- `1536x1024` (横版)

**请求示例**:

```python
import requests
import os

API_ENDPOINT = os.getenv("IMAGE_API_ENDPOINT", "https://api.openai.com/v1")
API_KEY = os.getenv("IMAGE_API_KEY")

with open("reference.png", "rb") as f:
    response = requests.post(
        f"{API_ENDPOINT}/images/edits",
        headers={"Authorization": f"Bearer {API_KEY}"},
        files={"image": ("ref.png", f, "image/png")},
        data={
            "model": "gpt-image-1",
            "prompt": "一个可爱的小女孩在公园里放风筝，纯白色背景",
            "size": "1024x1024"
        },
        timeout=240
    )

result = response.json()
image_b64 = result["data"][0]["b64_json"]
```

**注意事项**:
- 参考图必须为 PNG 格式
- 文件大小建议 <5MB（超过会被 API 拒绝）
- 超时时间建议设置为 240s

---

### 2. dall-e-3（备用，文生图）

**特点**：
- 纯文本生图（text-to-image）
- 不依赖参考图，但风格可能不稳定
- 提示词理解能力强

**API 端点**: `/images/generations`

**支持的尺寸**（固定三选一）:
- `1024x1024` (正方形)
- `1024x1792` (竖版)
- `1792x1024` (横版)

**请求示例**:

```python
import requests
import os

API_ENDPOINT = os.getenv("IMAGE_API_ENDPOINT", "https://api.openai.com/v1")
API_KEY = os.getenv("IMAGE_API_KEY")

response = requests.post(
    f"{API_ENDPOINT}/images/generations",
    headers={"Authorization": f"Bearer {API_KEY}"},
    json={
        "model": "dall-e-3",
        "prompt": "一个可爱的小女孩在公园里放风筝，纯白色背景",
        "size": "1024x1024",
        "response_format": "b64_json"
    },
    timeout=240
)

result = response.json()
image_b64 = result["data"][0]["b64_json"]
```

**注意事项**:
- dall-e-3 尺寸只能三选一，生成后再按目标尺寸缩放
- 设置 `response_format: "b64_json"` 可直接拿到 base64，省去额外下载

---

## 错误处理

### 常见错误码

| 错误码 | 错误信息 | 原因 | 解决方法 |
|--------|---------|------|---------|
| 500 | `server error` | gpt-image-1 服务异常 | 切换到 dall-e-3 |
| 403 | `model not accessible` | API Key 无该模型权限 | 切换到 dall-e-3 或开通权限 |
| 408 | `timeout` | 请求超时 | 增加 timeout 参数到 240s |
| 413 | `Payload Too Large` | 参考图太大 | 压缩图片到 1024px |
| 429 | `rate limit exceeded` | 调用频率/额度超限 | 降低频率或检查账户额度 |

### 重试策略

```python
def generate_with_retry(func, max_retries=2):
    for i in range(max_retries):
        try:
            return func()
        except Exception as e:
            if i == max_retries - 1:
                raise
            print(f"重试 {i+1}/{max_retries}: {e}")
            time.sleep(2)
```

---

## Prompt 最佳实践

### 插画生成的 Prompt 结构

```
[风格锚定] + [场景描述] + [背景要求]
```

**示例**:

```python
# 风格锚定
style = "参照参考图的温暖水彩风格"

# 场景描述
scene = "一个穿着粉色连衣裙的小女孩，手里拿着一个蓝色风筝，开心地在草地上奔跑"

# 背景要求
background = "纯白色背景"

prompt = f"{style}，{scene}，{background}。"
```

### 提高风格一致性的技巧

1. **明确风格关键词**：水彩、扁平、线条、色调等
2. **保持结构一致**：所有 prompt 使用相同的开头和结尾
3. **使用参考图**：gpt-image-1 的图生图效果比纯文本稳定
4. **测试迭代**：先生成 1-2 张样图，确认风格后再批量

---

## 性能优化

### DPI 计算与尺寸转换

```python
def mm_to_pixels(width_mm, height_mm, dpi=300):
    """将毫米转换为像素（印刷标准 300 DPI）"""
    width_px = round(width_mm / 25.4 * dpi)
    height_px = round(height_mm / 25.4 * dpi)
    return width_px, height_px

# 示例：55x72mm 名片
width_px, height_px = mm_to_pixels(55, 72)
# 结果: 650x850 px
```

### 参考图压缩

```python
from PIL import Image

def compress_ref_image(path, max_size=1024):
    img = Image.open(path)
    img.thumbnail((max_size, max_size), Image.LANCZOS)
    img.save("/tmp/compressed.png", "PNG", optimize=True)
    return "/tmp/compressed.png"
```

---

## 安全注意事项

⚠️ **重要提醒**：
- 不要将 API 密钥提交到公开仓库
- 使用环境变量或密钥管理服务存储敏感信息
- 定期检查 API 调用量，避免超额费用
- 为 API 密钥设置使用限额和权限控制
