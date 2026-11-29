# streamlit_projects

多子项目 Python 库 + Streamlit 统一入口。

## 文档

- [本地测试（WSL2）](docs/local_testing_wsl2.md)
- [Docker 部署](deploy/docker/README.md)

## 入口

- Docker 部署：`docker compose up -d --build`
- 本地调试：`streamlit run web/app.py`

## 结构

- `src/streamlit_projects/core/`：公共配置、日志、文件和 FFmpeg 能力
- `src/streamlit_projects/features/`：按工具纵向组织的子项目，每个子项目包含 `models.py`、`service.py`、`cli.py`、`page.py`
- `src/streamlit_projects/ui/`：Streamlit 共享界面工具
- `src/streamlit_projects/vendors/`：吸收进来的第三方源码
- `web/pages/`：Streamlit 多页面薄壳，只负责调用对应子项目的页面渲染函数

## 工具

- 视频分割
- 音视频转换
- 分卷邮件发送
- 抖音下载
- B站下载
