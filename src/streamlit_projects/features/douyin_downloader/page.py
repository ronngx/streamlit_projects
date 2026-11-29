from pathlib import Path

import streamlit as st

from streamlit_projects.core.config import env
from streamlit_projects.core.logging import configure_logging, logging_run, new_run_id
from streamlit_projects.features.douyin_downloader.service import run
from streamlit_projects.ui.download import render_auto_download, render_download_cleanup_status


def reset_share_text() -> None:
    st.session_state["douyin_share_text"] = ""


def render() -> None:
    configure_logging()
    st.set_page_config(page_title="抖音下载", layout="wide")
    render_download_cleanup_status()

    share_text = st.text_area("分享链接或文案", height=120, key="douyin_share_text")
    st.button("重置", on_click=reset_share_text)
    output_dir = st.text_input("输出目录", value=env("DOUYIN_OUTPUT_DIR", str(Path.cwd() / "downloads")))
    if not env("DOUYIN_COOKIE"):
        st.warning("未配置 DOUYIN_COOKIE；新版抖音作品详情通常需要有效的浏览器 Cookie。")

    if st.button("开始下载", type="primary"):
        with logging_run(new_run_id()):
            result = run(share_text, output_dir)

        st.success(f"下载 {len(result.downloaded)} 个文件，失败 {len(result.failures)} 个")
        if result.downloaded:
            st.subheader("下载结果")
            for item in result.downloaded:
                st.write(f"{item.kind} | {item.path}")
            render_auto_download(
                [item.path for item in result.downloaded],
                delete_after_download=True,
                cleanup_root=result.output_dir,
            )
        if result.failures:
            st.subheader("失败信息")
            for item in result.failures:
                st.write(f"{item.stage} | {item.reason}")
