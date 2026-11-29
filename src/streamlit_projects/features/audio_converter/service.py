from pathlib import Path
import subprocess
import time

from streamlit_projects.features.audio_converter.models import ConvertRunResult, FailedItem
from streamlit_projects.core.logging import get_logger

logger = get_logger(__name__)


def convert_one(ffmpeg_path: str, input_file: Path, output_ext: str) -> Path:
    output_file = input_file.with_suffix(f".{output_ext}")
    command = [ffmpeg_path, "-hide_banner", "-ignore_unknown", "-y", "-i", str(input_file)]
    if output_ext.lower() == "mp4":
        command.extend(["-c:v", "libx264", "-c:a", "aac"])
    command.append(str(output_file))
    started_at = time.monotonic()
    logger.info("action=convert_start input=%s output=%s", input_file, output_file)
    logger.debug("action=convert_command command=%s", " ".join(command))
    subprocess.run(command, check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    elapsed_ms = int((time.monotonic() - started_at) * 1000)
    logger.info("action=convert_done input=%s output=%s elapsed_ms=%s", input_file, output_file, elapsed_ms)
    return output_file


def run(input_dir: str, source_exts: list[str], target_ext: str, ffmpeg_path: str) -> ConvertRunResult:
    root_dir = Path(input_dir)
    outputs: list[Path] = []
    failures: list[FailedItem] = []
    source_set = {ext.lower().lstrip(".") for ext in source_exts}
    logger.info(
        "action=task_start input_dir=%s source_exts=%s target_ext=%s",
        root_dir,
        ",".join(sorted(source_set)),
        target_ext,
    )

    for item in root_dir.iterdir():
        if not item.is_file() or item.suffix.lower().lstrip(".") not in source_set:
            continue
        try:
            outputs.append(convert_one(ffmpeg_path, item, target_ext.lstrip(".")))
        except subprocess.CalledProcessError as exc:
            logger.exception("action=convert_failed input=%s", item)
            failures.append(FailedItem(item, str(exc)))

    logger.info("action=task_done outputs=%s failures=%s", len(outputs), len(failures))
    return ConvertRunResult(outputs=outputs, failures=failures)
