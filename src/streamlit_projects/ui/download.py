from pathlib import Path
import shutil
import tempfile
import zipfile

import streamlit as st

from streamlit_projects.core.logging import get_logger

logger = get_logger(__name__)


def mime_type(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".zip":
        return "application/zip"
    if suffix == ".mp4":
        return "video/mp4"
    if suffix == ".mkv":
        return "video/x-matroska"
    if suffix == ".mov":
        return "video/quicktime"
    if suffix == ".jpg" or suffix == ".jpeg":
        return "image/jpeg"
    if suffix == ".png":
        return "image/png"
    if suffix == ".webp":
        return "image/webp"
    return "application/octet-stream"


def cleanup_download_temp_dirs() -> None:
    for temp_dir in st.session_state.pop("_download_temp_dirs", []):
        shutil.rmtree(temp_dir, ignore_errors=True)


def delete_source_files(paths: list[Path], cleanup_root: Path) -> tuple[int, list[str]]:
    root = cleanup_root.resolve()
    deleted = 0
    errors: list[str] = []
    parents: set[Path] = set()

    for path in paths:
        source = path.resolve()
        if source == root or not source.is_relative_to(root):
            errors.append(f"拒绝删除输出目录外的文件：{path}")
            continue
        parents.add(source.parent)
        try:
            if source.exists():
                source.unlink()
                deleted += 1
        except OSError as exc:
            logger.warning("action=download_source_cleanup_failed path=%s error=%s", source, exc)
            errors.append(f"删除服务器文件失败：{source}")

    for parent in sorted(parents, key=lambda item: len(item.parts), reverse=True):
        while parent != root and parent.is_relative_to(root):
            try:
                parent.rmdir()
            except OSError:
                break
            parent = parent.parent

    return deleted, errors


def cleanup_after_frontend_download(paths: list[Path], temp_dir: Path | None, cleanup_root: Path) -> None:
    deleted, errors = delete_source_files(paths, cleanup_root)
    if temp_dir:
        try:
            shutil.rmtree(temp_dir)
        except OSError as exc:
            logger.warning("action=download_archive_cleanup_failed path=%s error=%s", temp_dir, exc)
            errors.append(f"删除服务器临时压缩包失败：{temp_dir}")
        temp_dirs = st.session_state.get("_download_temp_dirs", [])
        st.session_state["_download_temp_dirs"] = [path for path in temp_dirs if path != temp_dir]

    st.session_state["_download_cleanup_deleted"] = deleted
    st.session_state["_download_cleanup_errors"] = errors


def render_download_cleanup_status() -> None:
    deleted = st.session_state.pop("_download_cleanup_deleted", None)
    errors = st.session_state.pop("_download_cleanup_errors", [])
    if deleted is not None:
        st.success(f"前端下载已触发，后台已删除 {deleted} 个服务器文件")
    for error in errors:
        st.warning(error)


def build_download_file(paths: list[Path]) -> tuple[Path, Path | None]:
    if len(paths) == 1:
        return paths[0], None
    temp_dir = Path(tempfile.mkdtemp(prefix="streamlit-download-"))
    archive_path = temp_dir / "result.zip"
    with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in paths:
            archive.write(path, arcname=path.name)
    return archive_path, temp_dir


def render_auto_download(
    paths: list[Path],
    button_label: str = "下载结果",
    delete_after_download: bool = False,
    cleanup_root: Path | None = None,
) -> None:
    if not paths:
        return
    if delete_after_download and cleanup_root is None:
        raise ValueError("启用下载后删除时必须提供 cleanup_root")
    cleanup_download_temp_dirs()

    download_path, temp_dir = build_download_file(paths)
    if temp_dir:
        st.session_state.setdefault("_download_temp_dirs", []).append(temp_dir)
    callback_options = {}
    if delete_after_download:
        # Streamlit caches the file bytes before registering the button. The click callback can
        # therefore remove the disk sources without interrupting the download response.
        callback_options = {
            "on_click": cleanup_after_frontend_download,
            "args": (paths, temp_dir, cleanup_root),
        }
    with open(download_path, "rb") as file:
        st.download_button(
            label=button_label,
            data=file,
            file_name=download_path.name,
            mime=mime_type(download_path),
            key=f"download_{download_path.name}",
            **callback_options,
        )

    st.html(
        f"""
        <script>
        (function() {{
            const label = {button_label!r};
            let tries = 0;
            const timer = setInterval(() => {{
                const buttons = document.querySelectorAll("button");
                const target = Array.from(buttons).find((button) => button.innerText.trim() === label);
                if (target) {{
                    target.click();
                    clearInterval(timer);
                    return;
                }}
                tries += 1;
                if (tries > 20) {{
                    clearInterval(timer);
                }}
            }}, 200);
        }})();
        </script>
        """,
        unsafe_allow_javascript=True,
    )
