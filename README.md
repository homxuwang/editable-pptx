# Editable PPTX Local

一个独立的本地 Python 项目，用于把单张或多张 PPT 页面图片转换成可编辑的 `.pptx`。

当前版本提取自 `banana-slides` 的核心链路，保留了这些能力：

- 单张 / 批量上传图片
- 基于 `MinerU + 百度 OCR` 的元素分析
- 基于百度图像修复的背景清理
- 导出可编辑 PPTX
- 提供独立前端页面：上传转换页 + API Key 配置页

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

## 页面使用

启动服务后可直接访问：

- `http://127.0.0.1:5010/`：图片上传与自动导出页面
- `http://127.0.0.1:5010/config`：项目配置页，用于保存 `MINERU_TOKEN`、`BAIDU_OCR_API_KEY` 等参数

页面层与后端 API 分离：

- 前端页面通过浏览器调用 `/api/*` 接口
- 后端负责配置持久化、图片分析和 `.pptx` 文件导出
- 上传成功后，前端会自动触发导出文件下载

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
