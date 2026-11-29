from pathlib import Path
import shutil
import subprocess
import time

from streamlit_projects.core.logging import get_logger

logger = get_logger(__name__)


def locate_tool(tool_name: str) -> str:
    command = shutil.which(tool_name)
    if command:
        logger.debug("action=tool_found tool=%s path=%s", tool_name, command)
        return command
    raise FileNotFoundError(f"未找到 {tool_name}，请先安装并加入 PATH")


def run_command(command: list[str]) -> str:
    started_at = time.monotonic()
    logger.debug("action=command_start command=%s", " ".join(command))
    completed = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    elapsed_ms = int((time.monotonic() - started_at) * 1000)
    if completed.returncode != 0:
        logger.error(
            "action=command_failed returncode=%s elapsed_ms=%s stderr=%s",
            completed.returncode,
            elapsed_ms,
            completed.stderr.strip(),
        )
        raise RuntimeError(
            "命令执行失败：\n"
            f"命令：{' '.join(command)}\n"
            f"返回码：{completed.returncode}\n"
            f"错误输出：{completed.stderr.strip()}"
        )
    logger.debug("action=command_done elapsed_ms=%s", elapsed_ms)
    return completed.stdout.strip()


def video_duration(ffprobe_path: str, video_path: Path) -> float:
    output = run_command(
        [
            ffprobe_path,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(video_path),
        ]
    )
    return float(output)
