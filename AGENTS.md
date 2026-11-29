# Repository Guidelines

## 项目结构与模块组织

本仓库是多工具 Python 库与 Streamlit 统一入口。核心源码位于 `src/streamlit_projects/`：

- `core/`：公共配置、日志、路径、文件扫描、FFmpeg 工具。
- `features/`：按工具纵向组织，每个子项目通常包含 `models.py`、`service.py`、`cli.py`、`page.py`。
- `ui/`：Streamlit 共享界面组件。
- `vendors/`：吸收进来的第三方源码，例如 `vendors/yutto/`。
- `web/pages/`：Streamlit 多页面薄壳，只调用对应 feature 的 `render()`。

运行产物和本地数据放在 `downloads/`、`logs/`，部署配置在 `Dockerfile`、`docker-compose.yml`、`deploy/`。

新增功能时优先新增一个 `features/<tool_name>/` 目录，不要把同一工具拆散到多个顶层包。页面文件只暴露 `render()`，避免在导入时执行下载、发送邮件等副作用。

## 构建、测试与开发命令

```bash
.venv/bin/pip install -e .
.venv/bin/python -m compileall -q src web
.venv/bin/streamlit run web/app.py
docker compose up -d --build
```

- `pip install -e .`：以可编辑模式安装项目并刷新 CLI 入口。
- `compileall`：做基础语法与导入编译检查。
- `streamlit run`：本地启动 Web UI。
- `docker compose up -d --build`：构建并启动容器部署。

常用 CLI：`video-splitter`、`audio-converter`、`mail-split-sender`、`douyin-downloader`、`bilibili-downloader`、`yutto`。

Docker 构建使用 Debian 和 PyPI 的默认软件源。

## 编码风格与命名约定

使用 Python 3.11+，4 空格缩进。业务逻辑放在 `service.py`，数据结构放在 `models.py`，命令行入口放在 `cli.py`，页面渲染放在 `page.py`。新增工具时使用小写下划线目录名，例如 `features/new_tool/`。

Python 代码保持直接、精简。输入校验应在上层完成，函数内部不要添加冗余类型判断、`None` 防御或宽泛 `try-except`。

导入路径使用完整包名，例如 `streamlit_projects.features.video_splitter.service`。不要重新引入旧顶层包名，如 `video_splitter`、`platform_core` 或 `yutto`。

## 测试指南

当前仓库没有完整 pytest 测试套件。提交前至少运行：

```bash
.venv/bin/python -m compileall -q src web
.venv/bin/bilibili-downloader -h
.venv/bin/yutto -h
```

涉及 Streamlit 页面时，还应启动 `web/app.py` 并手动检查对应页面可打开。

如果修改 Docker 或依赖，请额外运行 `docker compose build app`。如果修改邮件、下载器或 FFmpeg 相关逻辑，请至少验证对应 CLI 的 `-h` 与一个最小本地流程。

## 提交与 Pull Request

当前历史提交信息较简短，例如 `重组项目目录结构`、`update`。建议后续使用清晰中文祈使句，说明主要变更范围，例如 `调整 Docker pip 镜像源`。

PR 应包含：变更摘要、验证命令、影响的工具页面、配置变更说明。涉及 UI 的改动请附截图或说明可访问路径。

## 安全与配置

不要提交 `.env`、账号 Cookie、邮箱授权码、下载文件或日志。配置示例维护在 `.env.example`，本地敏感值通过环境变量或 `.env` 注入。
