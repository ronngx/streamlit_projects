from pathlib import Path
import sys

import streamlit as st

project_root = Path(__file__).resolve().parents[1]
src_dir = project_root / "src"
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from streamlit_projects.core.logging import configure_logging

configure_logging()

st.set_page_config(page_title="本地工具库", layout="wide")
st.title("本地工具库")
st.write("从左侧页面选择功能。")
st.page_link("pages/01_视频分割.py", label="视频分割")
st.page_link("pages/02_音视频转换.py", label="音视频转换")
st.page_link("pages/03_分卷邮件发送.py", label="分卷邮件发送")
st.page_link("pages/04_抖音下载.py", label="抖音下载")
st.page_link("pages/05_B站下载.py", label="B站下载")
