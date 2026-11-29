from pathlib import Path

import streamlit as st

from streamlit_projects.core.ffmpeg import locate_tool
from streamlit_projects.core.logging import configure_logging, logging_run, new_run_id
from streamlit_projects.features.video_splitter.service import run


def render() -> None:
    configure_logging()
    st.set_page_config(page_title="视频分割", layout="wide")
    st.title("视频分割")

    input_dir = st.text_input("输入目录", value=str(Path.cwd()))
    target_mb = st.number_input("目标大小(MB)", min_value=1, max_value=4096, value=100, step=1)
    ffmpeg_path = st.text_input("ffmpeg 路径", value="")
    ffprobe_path = st.text_input("ffprobe 路径", value="")

    if st.button("开始分割", type="primary"):
        with logging_run(new_run_id()):
            ffmpeg_cmd = ffmpeg_path or locate_tool("ffmpeg")
            ffprobe_cmd = ffprobe_path or locate_tool("ffprobe")
            result = run(input_dir, int(target_mb), ffmpeg_cmd, ffprobe_cmd)

        st.success(f"输出 {len(result.outputs)} 个分片，失败 {len(result.failures)} 个文件")
        if result.outputs:
            st.subheader("输出文件")
            for item in result.outputs:
                st.write(str(item))
        if result.failures:
            st.subheader("失败文件")
            for item in result.failures:
                st.write(f"{item.path} | {item.reason}")

