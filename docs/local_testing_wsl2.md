# 本地测试（WSL2）

当前本地环境：

- 系统：Ubuntu 22.04.5 LTS
- 内核：`5.15.167.4-microsoft-standard-WSL2`

## 测试目标

- 验证依赖安装正确
- 验证 `src/` 里的四个子包可导入
- 验证 Streamlit 页面能启动
- 验证各功能页的输入输出链路

## 快速检查清单

- [ ] 安装系统依赖
- [ ] 创建虚拟环境
- [ ] 安装项目依赖
- [ ] 执行语法检查
- [ ] 执行导入检查
- [ ] 启动 Streamlit
- [ ] 打开四个功能页做一次手动测试

## 1. 安装依赖

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip ffmpeg
```

## 2. 创建虚拟环境

```bash
cd /home/srx/streamlit_projects
python3 -m venv .venv
.venv/bin/pip install -U pip
.venv/bin/pip install -e .
```

## 3. 语法检查

```bash
.venv/bin/python -m compileall -q src web
```

## 4. 导入检查

```bash
.venv/bin/python - <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, str(Path('src').resolve()))
from streamlit_projects.features.video_splitter.service import run as video_split
from streamlit_projects.features.audio_converter.service import run as audio_convert
from streamlit_projects.features.mail_split_sender.service import run as mail_send
from streamlit_projects.features.douyin_downloader.service import run as douyin_download
print("imports-ok")
PY
```

## 5. 启动网页

```bash
.venv/bin/python -m streamlit run web/app.py
.venv/bin/python -m streamlit run web/app.py --server.address 0.0.0.0 --server.port 8501
```

默认访问地址：

- `http://127.0.0.1:8501`

## 6. 查看日志

默认日志文件：

```bash
tail -f logs/streamlit-projects.log
```

临时开启 DEBUG 日志：

```bash
APP_LOG_LEVEL=DEBUG .venv/bin/python -m streamlit run web/app.py
```

也可以指定日志目录：

```bash
APP_LOG_DIR=/tmp/streamlit-projects-logs .venv/bin/python -m streamlit run web/app.py
```

每次点击功能按钮会生成一个 `run_id`，同一次任务的日志会带同一个 `run_id`，方便过滤：

```bash
grep 'run_id=abcd1234' logs/streamlit-projects.log
```

## 7. 功能测试建议

### 视频分割

- 准备一个大于 100MB 的视频目录
- 打开“视频分割”页面
- 输入目录
- 输入目标大小
- 点击“开始分割”
- 观察输出文件列表和失败列表

### 音视频转换

- 准备一个包含 `mp3 / mp4 / mkv` 等文件的目录
- 打开“音视频转换”页面
- 输入目录
- 填写源扩展名
- 填写目标扩展名
- 点击“开始转换”
- 观察输出文件列表和失败列表

### 分卷邮件发送

- 先在 `.env` 写入邮箱配置
- 打开“分卷邮件发送”页面
- 上传一个本地文件
- 补齐发件人、授权码、收件人和 SMTP 信息
- 点击“开始发送”
- 观察发送记录和失败信息

### 抖音下载

- 在启动 Streamlit 前执行 `export DOUYIN_COOKIE='从浏览器网络请求中复制的完整 Cookie'`
- 粘贴分享文案或分享链接
- 打开“抖音下载”页面
- 填写输出目录
- 点击“开始下载”
- 确认浏览器自动下载结果，并在下载触发后检查服务器源文件和空目录已经删除

## 8. 一键检查脚本

也可以直接运行脚本：

```bash
bash scripts/local_test_wsl2.sh
```

## 9. 常见问题

- `ffmpeg` 找不到：确认 `sudo apt install -y ffmpeg`
- 页面打不开：确认 `streamlit run` 进程已启动
- 导入失败：确认 `.venv/bin/pip install -e .` 已执行
- 页面只显示简短失败信息：查看 `logs/streamlit-projects.log`，里面有完整堆栈
