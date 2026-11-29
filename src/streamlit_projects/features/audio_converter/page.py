from pathlib import Path

import streamlit as st

from streamlit_projects.core.ffmpeg import locate_tool
from streamlit_projects.core.logging import configure_logging, logging_run, new_run_id
from streamlit_projects.features.audio_converter.service import run


def render() -> None:
    configure_logging()
    st.set_page_config(page_title="音视频转换", layout="wide")
    st.title("音视频转换")

    input_dir = st.text_input("输入目录", value=str(Path.cwd()))
    source_exts = st.text_input("源扩展名", value="mp3,flac,aac,mp4,mov,mkv,mpeg,avi,m4a")
    target_ext = st.text_input("目标扩展名", value="wav")
    ffmpeg_path = st.text_input("ffmpeg 路径", value="")

    if st.button("开始转换", type="primary"):
        with logging_run(new_run_id()):
            ffmpeg_cmd = ffmpeg_path or locate_tool("ffmpeg")
            result = run(
                input_dir,
                [ext.strip() for ext in source_exts.split(",") if ext.strip()],
                target_ext.strip(),
                ffmpeg_cmd,
            )

        st.success(f"输出 {len(result.outputs)} 个文件，失败 {len(result.failures)} 个文件")
        if result.outputs:
            st.subheader("输出文件")
            for item in result.outputs:
                st.write(str(item))
        if result.failures:
            st.subheader("失败文件")
            for item in result.failures:
                st.write(f"{item.path} | {item.reason}")

