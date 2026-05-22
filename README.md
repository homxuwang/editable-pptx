# Editable PPTX Local

一个独立的本地 Python 项目，用于把单张或多张 PPT 页面图片转换成可编辑的 `.pptx`。

当前版本提取自 `banana-slides` 的核心链路，保留了这些能力：

- 单张 / 批量上传图片
- 基于 `MinerU + 百度 OCR` 的元素分析
- 基于百度图像修复的背景清理
- 导出可编辑 PPTX

## 目录

```text
editable-pptx-local/
  app.py
  pyproject.toml
  .env.example
  src/
    api.py
    settings.py
    config_store.py
    services/
    utils/
  storage/
```

## 安装

```bash
cd editable-pptx-local
uv sync
```

或：

```bash
cd editable-pptx-local
pip install -e .
```

## 配置

先复制环境变量模板：

```bash
cp .env.example .env.local
```

至少需要配置：

- `MINERU_TOKEN`
- `BAIDU_OCR_API_KEY`

## 启动

```bash
python app.py
```

默认服务地址：

- `http://127.0.0.1:5010`

## API

### 1. 查看健康状态

`GET /api/health`

### 2. 查看当前配置

`GET /api/config`

### 3. 保存配置

`POST /api/config`

JSON 示例：

```json
{
  "MINERU_TOKEN": "your-token",
  "BAIDU_OCR_API_KEY": "your-baidu-key",
  "MINERU_API_BASE": "https://mineru.net"
}
```

### 4. 图片转可编辑 PPTX

`POST /api/convert`

`multipart/form-data` 字段：

- `file` 或 `files`
- `filename` 可选
- `extractor_method` 可选，默认 `hybrid`
- `inpaint_method` 可选，默认 `baidu`
- `max_depth` 可选，默认 `1`
- `max_workers` 可选，默认 `4`

返回结果里会包含 `download_url`。

## 当前限制

- 文本样式增强暂时关闭，当前优先保证结构化拆解和可编辑导出链路独立可用。
- 背景修复当前使用百度图像修复链路；`hybrid/generative` 模式还没有在这个新项目里恢复。

