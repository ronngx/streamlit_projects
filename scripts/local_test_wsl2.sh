#!/usr/bin/env bash
set -euo pipefail

python3 -m venv .venv
.venv/bin/pip install -U pip
.venv/bin/pip install -e .
.venv/bin/python -m compileall -q src web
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
