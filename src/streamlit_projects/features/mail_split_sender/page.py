from pathlib import Path
import tempfile

import streamlit as st

from streamlit_projects.core.logging import configure_logging, logging_run, new_run_id
from streamlit_projects.features.mail_split_sender.config import load_settings
from streamlit_projects.features.mail_split_sender.service import run


def render() -> None:
    configure_logging()
    st.set_page_config(page_title="分卷邮件发送", layout="wide")
    st.title("分卷邮件发送")

    settings = load_settings()
    uploaded_file = st.file_uploader("选择要发送的文件")
    st.caption(f"配置文件：{settings.config_path}")
    st.subheader("当前配置")
    col1, col2 = st.columns(2)
    with col1:
        st.caption("发件人")
        st.text(settings.mail_config.sender)
        st.caption("收件人")
        st.text(settings.mail_config.receiver)
    with col2:
        st.caption("SMTP")
        st.text(f"{settings.mail_config.smtp_server}:{settings.mail_config.smtp_port}")
        st.caption("工作目录")
        st.text(settings.work_dir)
    st.caption(f"授权码：{'已配置' if settings.mail_config.password else '未配置'}")

    if st.button("开始发送", type="primary"):
        with logging_run(new_run_id()):
            with tempfile.TemporaryDirectory() as temp_root:
                source_path = Path(temp_root) / uploaded_file.name
                source_path.write_bytes(uploaded_file.getbuffer())
                result = run(
                    str(source_path),
                    settings.mail_config,
                    settings.work_dir,
                )

        st.success(f"分卷 {len(result.part_files)} 个，发送 {len(result.sent_parts)} 个，失败 {len(result.failures)} 个")
        if result.sent_parts:
            st.subheader("发送记录")
            for item in result.sent_parts:
                st.write(f"{item.index}/{item.total} | {item.path}")
        if result.failures:
            st.subheader("失败信息")
            for item in result.failures:
                st.write(f"{item.stage} | {item.reason}")
