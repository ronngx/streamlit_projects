# 在家里的 Unraid 部署 Streamlit Projects

本文记录在家庭 Unraid 服务器中部署本项目的步骤。部署方式使用仓库自带的 `docker-compose.yml`，由两个容器组成：

- `app`：运行 Streamlit 应用，内部端口 `8501`
- `nginx`：对外提供 Web 访问并反向代理 Streamlit 应用

推荐部署目录：

```text
/mnt/user/appdata/streamlit_projects
```

运行数据目录：

```text
/mnt/user/appdata/streamlit_projects/config
/mnt/user/appdata/streamlit_projects/logs
/mnt/user/appdata/streamlit_projects/downloads
```

## 1. 准备 Unraid 环境

在 Unraid Web 管理后台确认：

1. `Settings -> Docker` 已启用 Docker。
2. `Apps` 已安装 Community Applications。
3. 从 `Apps` 安装 `Docker Compose Manager` 插件。

如果不想用 Compose Manager，也可以直接在 Unraid 的 Terminal 中执行 `docker compose` 命令。

## 2. 拉取项目代码

打开 Unraid 右上角 `Terminal`，进入 `appdata`：

```bash
cd /mnt/user/appdata
git clone <你的仓库地址> streamlit_projects
cd /mnt/user/appdata/streamlit_projects
```

如果已经通过 SMB 或其他方式把项目放到了 Unraid，只需要进入项目目录：

```bash
cd /mnt/user/appdata/streamlit_projects
```

## 3. 创建环境配置

复制环境变量模板：

```bash
cp .env.example .env
```

编辑 `.env`：

```bash
nano .env
```

家用 Unraid 推荐配置：

```bash
DOUYIN_OUTPUT_DIR=downloads
DOUYIN_COOKIE='从浏览器网络请求中复制的完整 Cookie'
APP_LOG_LEVEL=INFO
APP_LOG_DIR=/app/logs
WEB_PORT=8500
```

说明：

- `WEB_PORT` 是 Unraid 主机对外访问端口。
- Unraid 管理后台通常会占用 `80` 或 `443`，所以这里建议使用 `8500`。
- `APP_LOG_DIR=/app/logs` 对应宿主机的 `./logs` 挂载目录。
- `DOUYIN_OUTPUT_DIR=downloads` 对应宿主机的 `./downloads` 挂载目录。
- `DOUYIN_COOKIE` 用于请求新版抖音作品详情。应从浏览器开发者工具的 Network 请求头中复制完整值，
  只保存在 `.env`，不要提交到 Git；失效后需要重新获取。

## 4. 创建持久化目录

```bash
mkdir -p config logs downloads
```

目录用途：

- `config`：保存工具配置文件，例如邮件拆分发送配置。
- `logs`：保存应用运行日志。
- `downloads`：保存下载、转码、拆分后的文件。

仓库已经包含 `config`、`deploy/docker/nginx.conf` 等基础文件，执行 `mkdir -p` 不会覆盖已有内容。

## 5. 使用 Compose Manager 部署

进入 Unraid Web 管理后台：

1. 打开 `Docker` 页面。
2. 找到 `Compose` 或 `Docker Compose Manager` 区域。
3. 新建一个 Compose 项目，例如 `streamlit_projects`。
4. `Compose File` 选择：

```text
/mnt/user/appdata/streamlit_projects/docker-compose.yml
```

5. 项目目录或工作目录选择：

```text
/mnt/user/appdata/streamlit_projects
```

6. 点击 `Compose Up` 或 `Up -d`。

首次启动会构建 `app` 镜像，需要下载 Python 依赖和安装 `ffmpeg`，耗时会比普通容器启动更久。

## 6. 使用命令行部署

如果直接使用 Terminal，执行：

```bash
cd /mnt/user/appdata/streamlit_projects
docker compose up -d --build
```

查看容器状态：

```bash
docker compose ps
```

查看启动日志：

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

## 7. 访问应用

在浏览器打开：

```text
http://<Unraid 的局域网 IP>:8500
```

例如：

```text
http://192.168.1.10:8500
```

正常结果：

1. 直接进入 Streamlit 首页。
2. 左侧可以切换视频拆分、音频转换、邮件拆分发送、抖音下载、B 站下载等页面。

## 8. 配置邮件拆分发送

邮件工具配置文件位于：

```text
config/mail_split_sender.toml
```

如果只想保留本地私有配置，可以从示例复制：

```bash
cp config/mail_split_sender.example.toml config/mail_split_sender.toml
nano config/mail_split_sender.toml
```

不要把邮箱授权码、Cookie、账号密码提交到 Git 仓库。

## 9. 更新项目

进入项目目录：

```bash
cd /mnt/user/appdata/streamlit_projects
```

拉取代码并重新构建：

```bash
git pull
docker compose up -d --build
```

清理不再使用的旧镜像：

```bash
docker image prune -f
```

## 10. 重启、停止和卸载

重启服务：

```bash
docker compose restart
```

停止服务：

```bash
docker compose down
```

停止并清理未使用镜像：

```bash
docker compose down
docker image prune -f
```

卸载项目时，先停止容器，再按需删除项目目录：

```bash
docker compose down
rm -rf /mnt/user/appdata/streamlit_projects
```

删除目录会同时删除配置、日志和下载文件。

## 11. 常见问题

### 访问不到页面

先确认容器状态：

```bash
cd /mnt/user/appdata/streamlit_projects
docker compose ps
```

再查看日志：

```bash
docker compose logs app --tail=100
docker compose logs nginx --tail=100
```

确认访问地址使用的是 `.env` 中的 `WEB_PORT`：

```text
http://<Unraid 的局域网 IP>:8500
```

### 端口被占用

如果 `WEB_PORT=8500` 也被占用，换成其他端口：

```bash
nano .env
```

例如：

```bash
WEB_PORT=8502
```

然后重启：

```bash
docker compose up -d
```

### 页面显示 502

通常是 `app` 容器没有启动成功：

```bash
docker compose ps
docker compose logs app --tail=150
```

修复后重新启动：

```bash
docker compose up -d --build
```

### 构建卡在安装依赖

构建过程使用 Debian 和 PyPI 的默认软件源。如果网络不稳定，重新构建：

```bash
docker compose build --no-cache app
docker compose up -d
```

### 下载文件找不到

下载和处理产物保存在：

```text
/mnt/user/appdata/streamlit_projects/downloads
```

应用日志保存在：

```text
/mnt/user/appdata/streamlit_projects/logs
```

可以在 Unraid 的 SMB 共享或 Terminal 中直接访问这些目录。
