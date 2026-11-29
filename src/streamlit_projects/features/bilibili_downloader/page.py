from pathlib import Path

import streamlit as st

from streamlit_projects.core.config import env
from streamlit_projects.core.logging import configure_logging, logging_run, new_run_id
from streamlit_projects.features.bilibili_downloader.models import BilibiliDownloadOptions
from streamlit_projects.features.bilibili_downloader.service import run_with_options
from streamlit_projects.ui.download import render_auto_download


def render() -> None:
    configure_logging()
    st.set_page_config(page_title="B站下载", layout="wide")
    st.title("B站下载")

    url = st.text_area("视频链接", height=100, key="bilibili_url")
    output_dir = st.text_input("输出目录", value=env("BILIBILI_OUTPUT_DIR", str(Path.cwd() / "downloads")))

    col_basic_1, col_basic_2, col_basic_3 = st.columns(3)
    with col_basic_1:
        batch = st.checkbox("批量下载", value=False)
    with col_basic_2:
        episodes = st.text_input("选集", value="1~-1")
    with col_basic_3:
        overwrite = st.checkbox("覆盖已有文件", value=False)

    col_quality_1, col_quality_2, col_quality_3 = st.columns(3)
    with col_quality_1:
        video_quality = st.selectbox(
            "视频清晰度",
            options=[127, 126, 125, 120, 116, 112, 100, 80, 74, 64, 32, 16],
            index=0,
        )
    with col_quality_2:
        audio_quality = st.selectbox("音频质量", options=[30251, 30255, 30250, 30280, 30232, 30216], index=0)
    with col_quality_3:
        num_workers = st.number_input("下载并发", min_value=1, max_value=32, value=8, step=1)

    st.subheader("资源")
    resource_cols = st.columns(4)
    with resource_cols[0]:
        download_video = st.checkbox("视频", value=True)
        download_audio = st.checkbox("音频", value=True)
    with resource_cols[1]:
        download_danmaku = st.checkbox("弹幕", value=True)
        download_subtitle = st.checkbox("字幕", value=True)
    with resource_cols[2]:
        download_cover = st.checkbox("封面", value=True)
        save_cover = st.checkbox("单独保存封面", value=False)
    with resource_cols[3]:
        download_chapter_info = st.checkbox("章节信息", value=True)
        with_metadata = st.checkbox("元数据", value=False)

    st.subheader("认证")
    auth = st.text_input("Cookie", value="", type="password")
    auth_file = st.text_input("认证文件", value="")
    auth_profile = st.text_input("认证 Profile", value="default")

    proxy = st.text_input("代理", value="auto")

    if st.button("开始下载", type="primary"):
        options = BilibiliDownloadOptions(
            url=url,
            output_dir=Path(output_dir),
            batch=batch,
            episodes=episodes,
            video_quality=int(video_quality),
            audio_quality=int(audio_quality),
            num_workers=int(num_workers),
            download_video=download_video,
            download_audio=download_audio,
            download_danmaku=download_danmaku,
            download_subtitle=download_subtitle,
            download_cover=download_cover,
            download_chapter_info=download_chapter_info,
            with_metadata=with_metadata,
            save_cover=save_cover,
            overwrite=overwrite,
            auth=auth,
            auth_file=auth_file,
            auth_profile=auth_profile,
            proxy=proxy,
        )

        with logging_run(new_run_id()):
            result = run_with_options(options)

        st.success(f"新增 {len(result.outputs)} 个文件，失败 {len(result.failures)} 个")
        if result.outputs:
            st.subheader("下载结果")
            for item in result.outputs:
                st.write(str(item))
            render_auto_download(result.outputs)
        if result.failures:
            st.subheader("失败信息")
            for item in result.failures:
                st.write(f"{item.stage} | {item.reason}")

