---
name: batch-image-gen
description: 根据目录中的需求文档和风格参考图，批量生成插画（图生图，支持去白底）
---

## 调用方式

`/batch-image-gen <目录路径>`

**可选参数**：
- 目录路径（也可在对话中提供）
- 输出格式：`png`（透明底）或 `jpg`（默认 jpg）
- 输出尺寸：如 `55x55mm`、`55x72mm`（默认从需求文档读取）
- 模型：`gpt-image-1`（默认）或 `dall-e-3`

---

## 执行步骤

### Step 1：扫描目录

用 `ls` 列出目录内容，识别：
- **需求文档**：`.md` 或 `.txt` 文件（包含插图名和场景描述）
- **风格参考图**：`风格参考*.png/jpg` 等图片文件（1-3张）

### Step 2：读取需求和参考图

- 用 Read 工具读取需求文档，提取每张插图的**编号、名称、场景描述**
- 用 Read 工具读取所有风格参考图，观察风格特征（色调、笔触、人物风格等）
- 从需求文档或用户描述中确认**输出格式**（透明底 PNG / JPG）和**尺寸**（mm）

### Step 3：准备参考图

调用 `./scripts/generate_images.py --check-ref <参考图路径>` 检查并压缩参考图：
- 若超过 5MB 则自动压缩到 1024px 以内
- 返回压缩后的图片路径

### Step 4：创建输出目录

```bash
mkdir -p "<目录路径>/output"
```

### Step 5：批量生图

调用 `./scripts/generate_images.py` 进行批量生成：

```bash
python ./scripts/generate_images.py \
  --ref-image <参考图路径> \
  --prompts "<prompt1>" "<prompt2>" "<prompt3>" \
  --names "<name1>" "<name2>" "<name3>" \
  --output-dir "<目录路径>/output" \
  --size-mm <宽度mm>x<高度mm> \
  --format <png|jpg> \
  --model <gpt-image-1|dall-e-3>
```

> 需先设置环境变量 `IMAGE_API_KEY`（OpenAI API Key）。可选设置 `IMAGE_API_ENDPOINT`（默认 `https://api.openai.com/v1`，兼容其它 OpenAI 协议服务时可覆盖）。

**Prompt 构建原则**：
- 开头：`"参照参考图的[风格描述]风格，"` — 锚定风格
- 中间：场景的具体描述（人物、动作、道具、背景、氛围）
- 结尾：`"纯白色背景。"` 或 `"背景..."` 视需求而定

### Step 6：展示结果

每张生成后用 Read 工具显示图片，汇总输出结果表格：

| 文件名 | 描述 | 状态 |
|--------|------|------|
| ... | ... | ✓ / ✗ |

若某张出错，记录错误并继续生成其他图，最后提示哪些需要重新生成。

---

## 脚本说明

`./scripts/generate_images.py` 提供以下功能：

1. **参考图检查与压缩**（`--check-ref`）
2. **图生图**（gpt-image-1，风格还原更好）
3. **文生图**（dall-e-3，备用）
4. **去白底透明化处理**（PNG 格式）
5. **DPI 计算和尺寸调整**（300 DPI）
6. **错误重试和模型切换**

## 参考文档

`./references/api_usage.md`：OpenAI 图像生成 API 使用说明

---

## 常见问题处理

| 错误 | 原因 | 处理 |
|------|------|------|
| `500 server error` | gpt-image-1 服务异常 | 切换到 dall-e-3 |
| `403 model not accessible` | API Key 无该模型权限 | 切换到 dall-e-3 |
| `timeout` | 网络超时 | 增加 timeout 到 240s，重试一次 |
| 参考图 >5MB | 文件太大 | 自动压缩到 1024px |
| 背景未完全去除 | 边缘颜色复杂 | 调整 tolerance 参数（默认 25）|
