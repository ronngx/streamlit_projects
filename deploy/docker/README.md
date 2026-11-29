# Docker 部署步骤

本文档只说明 Docker 部署方式。应用由 `docker compose` 管理，包含两个服务：

- `app`：运行 Streamlit 应用
- `nginx`：对外提供 HTTP 访问并反向代理 Streamlit 应用

## 1. 安装 Docker

在服务器上安装 Docker 和 Docker Compose 插件。

Ubuntu 可以使用 Docker 官方安装脚本：

```bash
curl -fsSL https://get.docker.com | sh
```

确认安装成功：

```bash
docker --version
docker compose version
```

## 2. 拉取项目代码

```bash
cd /opt
git clone <你的仓库地址> streamlit_projects
cd /opt/streamlit_projects
```

## 3. 创建应用环境配置

```bash
cp .env.example .env
nano .env
```

按需填写邮件、抖音下载目录等配置。建议保留：

```bash
DOUYIN_OUTPUT_DIR=downloads
DOUYIN_COOKIE='从浏览器网络请求中复制的完整 Cookie'
APP_LOG_LEVEL=INFO
APP_LOG_DIR=/app/logs
WEB_PORT=80
```

抖音 Cookie 获取方式：浏览器打开 `https://www.douyin.com/`，在开发者工具的 Network 面板中选择一个
`www.douyin.com` 请求，从 Request Headers 复制完整的 `Cookie`。不要使用 `document.cookie`，它无法读取
HttpOnly Cookie。Cookie 属于敏感信息，只保存在未提交到 Git 的 `.env` 中；失效后重新获取并重启 `app` 服务。

## 4. 创建持久化目录

```bash
mkdir -p logs downloads
```

目录用途：

- `logs`：保存应用日志
- `downloads`：保存下载或处理后的文件

## 5. 启动服务

构建过程使用 Debian 和 PyPI 的默认软件源。

```bash
docker compose up -d --build
```

查看容器状态：

```bash
docker compose ps
```

如果之前构建卡在 `apt-get install ffmpeg`，先中断旧构建，再重新执行：

```bash
docker compose build --no-cache app
docker compose up -d
```

## 6. 验证访问

浏览器访问服务器地址：

```text
http://<服务器 IP 或域名>
```

预期结果：

1. 直接进入 Streamlit 首页
2. 左侧页面切换、上传、下载功能正常

命令行验证服务可访问：

```bash
curl -I http://127.0.0.1
```

预期返回包含：

```text
HTTP/1.1 200 OK
```

## 7. 查看日志

查看所有服务日志：

```bash
docker compose logs -f
```

只看应用日志：

```bash
docker compose logs -f app
```

只看 nginx 日志：

```bash
docker compose logs -f nginx
```

查看应用写入的滚动日志：

```bash
tail -f logs/streamlit-projects.log
```

## 8. 更新项目

```bash
cd /opt/streamlit_projects
git pull
docker compose up -d --build
```

清理旧镜像：

```bash
docker image prune -f
```

## 9. 重启或停止服务

重启：

```bash
docker compose restart
```

停止：

```bash
docker compose down
```

停止并删除未使用镜像：

```bash
docker compose down
docker image prune -f
```

## 10. 常见问题排查

容器没有启动：

```bash
docker compose ps
docker compose logs app
docker compose logs nginx
```

页面提示 502：

```bash
docker compose ps
docker compose logs app
```

端口 80 被占用：

```bash
ss -lntp | grep ':80'
```

如果占用进程是宿主机 nginx，并且只使用 Docker 部署，可以停掉宿主机 nginx 后重新启动：

```bash
systemctl stop nginx
systemctl disable nginx
docker compose up -d
```

如果暂时不想处理占用进程，可以把 Docker 对外端口改成 `8080`：

```bash
sed -i 's/^WEB_PORT=.*/WEB_PORT=8080/' .env
docker compose up -d
```

改成 `8080` 后访问：

```text
http://<服务器 IP 或域名>:8080
```
