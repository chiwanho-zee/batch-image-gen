# batch-image-gen

根据目录中的需求文档和风格参考图，批量生成插画（图生图，支持去白底）。基于 OpenAI 图像生成 API。

## 功能

- 📁 扫描目录，自动识别需求文档（`.md`/`.txt`）和风格参考图
- 🎨 图生图（`gpt-image-1`）保持风格一致，文生图（`dall-e-3`）作备用
- 🪄 PNG 去白底透明化处理（flood-fill 算法）
- 📐 按毫米尺寸 + 300 DPI 自动换算像素
- 🔁 错误重试与模型切换

## 环境要求

```bash
pip install requests numpy pillow
```

设置环境变量：

```bash
export IMAGE_API_KEY="你的 OpenAI API Key"
# 可选：兼容其它 OpenAI 协议服务时覆盖端点（默认 https://api.openai.com/v1）
export IMAGE_API_ENDPOINT="https://api.openai.com/v1"
```

## 使用

### 作为脚本直接调用

```bash
# 检查/压缩参考图
python scripts/generate_images.py --check-ref 风格参考.png

# 批量生成
python scripts/generate_images.py \
  --ref-image 风格参考.png \
  --prompts "参照参考图水彩风格，小女孩放风筝，纯白背景。" "参照参考图水彩风格，男孩骑车，纯白背景。" \
  --names "放风筝" "骑车" \
  --output-dir ./output \
  --size-mm 55x72 \
  --format png \
  --model gpt-image-1
```

### 作为 AI Agent Skill

详见 [`SKILL.md`](SKILL.md)，调用方式：`/batch-image-gen <目录路径>`。

## 参数

| 参数 | 说明 |
|------|------|
| `--ref-image` | 风格参考图路径 |
| `--prompts` | 提示词列表（空格分隔多个） |
| `--names` | 输出文件名列表（与 prompts 一一对应） |
| `--output-dir` | 输出目录（默认 `./output`） |
| `--size-mm` | 输出尺寸，格式 `宽x高`，单位 mm（如 `55x72`） |
| `--format` | `png`（透明底）或 `jpg`（默认 jpg） |
| `--model` | `gpt-image-1`（默认）或 `dall-e-3` |

## 文档

- [`SKILL.md`](SKILL.md)：Skill 调用说明与执行步骤
- [`references/api_usage.md`](references/api_usage.md)：OpenAI 图像生成 API 使用说明

## 安全

- API 密钥通过环境变量读取，**不要硬编码或提交到仓库**
- `.gitignore` 已排除 `output/`、`.env` 等敏感/临时文件
