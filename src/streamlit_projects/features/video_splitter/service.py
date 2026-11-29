from pathlib import Path
import shutil
import time

from streamlit_projects.core.files import scan_video_files
from streamlit_projects.core.ffmpeg import run_command, video_duration
from streamlit_projects.core.logging import get_logger
from streamlit_projects.features.video_splitter.models import FailedItem, SplitRunResult

TARGET_SIZE_MB = 100
SEGMENT_SAFETY_FACTOR = 0.92
MIN_SEGMENT_SECONDS = 1.0
MAX_RETRY_PER_FILE = 8

logger = get_logger(__name__)


def estimate_segment_seconds(file_size: int, duration_seconds: float, target_bytes: int) -> float:
    estimated = duration_seconds * target_bytes / file_size * SEGMENT_SAFETY_FACTOR
    if estimated < MIN_SEGMENT_SECONDS:
        return MIN_SEGMENT_SECONDS
    if estimated >= duration_seconds:
        return max(MIN_SEGMENT_SECONDS, duration_seconds / 2.0)
    return estimated


def prepare_clean_temp_dir(temp_dir: Path) -> None:
    if temp_dir.exists():
        shutil.rmtree(temp_dir, ignore_errors=True)
    temp_dir.mkdir(parents=True, exist_ok=True)


def split_video_once(ffmpeg_path: str, input_video: Path, segment_seconds: float, temp_output_dir: Path) -> list[Path]:
    pattern = temp_output_dir / f"{input_video.stem}_part_%05d{input_video.suffix}"
    run_command(
        [
            ffmpeg_path,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(input_video),
            "-map",
            "0",
            "-c",
            "copy",
            "-f",
            "segment",
            "-segment_time",
            f"{segment_seconds:.3f}",
            "-reset_timestamps",
            "1",
            str(pattern),
        ]
    )
    parts = sorted(temp_output_dir.glob(f"{input_video.stem}_part_*{input_video.suffix}"))
    if not parts:
        raise RuntimeError(f"分割后未生成分片：{input_video}")
    return parts


def build_unique_target_path(target_dir: Path, file_name: str) -> Path:
    candidate = target_dir / file_name
    if not candidate.exists():
        return candidate
    index = 1
    while True:
        new_candidate = target_dir / f"{candidate.stem}_dup{index:03d}{candidate.suffix}"
        if not new_candidate.exists():
            return new_candidate
        index += 1


def split_and_move_parts(
    ffmpeg_path: str,
    ffprobe_path: str,
    source_file: Path,
    root_stem: str,
    target_bytes: int,
    serial_start: int,
) -> tuple[list[Path], int]:
    source_size = source_file.stat().st_size
    duration_seconds = video_duration(ffprobe_path, source_file)
    segment_seconds = estimate_segment_seconds(source_size, duration_seconds, target_bytes)
    logger.debug(
        "action=split_estimated file=%s size=%s duration=%.3f target_bytes=%s segment_seconds=%.3f",
        source_file,
        source_size,
        duration_seconds,
        target_bytes,
        segment_seconds,
    )

    retry = 0
    temp_parts: list[Path] = []
    used_temp_dir: Path | None = None

    while retry < MAX_RETRY_PER_FILE:
        temp_dir = source_file.parent / f".split_tmp_{source_file.stem}_{int(time.time() * 1000)}_{retry}"
        prepare_clean_temp_dir(temp_dir)
        logger.debug("action=split_attempt file=%s retry=%s temp_dir=%s", source_file, retry, temp_dir)

        try:
            temp_parts = split_video_once(ffmpeg_path, source_file, segment_seconds, temp_dir)
            used_temp_dir = temp_dir
        except RuntimeError:
            logger.exception("action=split_attempt_failed file=%s retry=%s", source_file, retry)
            shutil.rmtree(temp_dir, ignore_errors=True)
            segment_seconds = max(MIN_SEGMENT_SECONDS, segment_seconds / 2.0)
            retry += 1
            continue

        if len(temp_parts) == 1 and temp_parts[0].stat().st_size >= source_size:
            logger.warning("action=split_no_effect file=%s retry=%s", source_file, retry)
            shutil.rmtree(temp_dir, ignore_errors=True)
            segment_seconds = max(MIN_SEGMENT_SECONDS, segment_seconds / 2.0)
            retry += 1
            continue

        break

    if not temp_parts or used_temp_dir is None:
        raise RuntimeError(f"无法稳定分割文件：{source_file}")

    moved_parts: list[Path] = []
    serial = serial_start

    for temp_part in temp_parts:
        target_name = f"{root_stem}_part{serial:04d}{source_file.suffix}"
        target_path = build_unique_target_path(source_file.parent, target_name)
        shutil.move(str(temp_part), str(target_path))
        moved_parts.append(target_path)
        logger.info("action=part_created source=%s output=%s size=%s", source_file, target_path, target_path.stat().st_size)
        serial += 1

    shutil.rmtree(used_temp_dir, ignore_errors=True)
    return moved_parts, serial


def split_large_video(ffmpeg_path: str, ffprobe_path: str, video_file: Path, target_bytes: int) -> list[Path]:
    logger.info("action=video_split_start file=%s size=%s target_bytes=%s", video_file, video_file.stat().st_size, target_bytes)
    root_stem = video_file.stem
    serial = 1
    first_parts, serial = split_and_move_parts(
        ffmpeg_path=ffmpeg_path,
        ffprobe_path=ffprobe_path,
        source_file=video_file,
        root_stem=root_stem,
        target_bytes=target_bytes,
        serial_start=serial,
    )

    pending_parts = list(first_parts)
    final_parts: list[Path] = []

    while pending_parts:
        current_part = pending_parts.pop(0)
        if current_part.stat().st_size <= target_bytes:
            final_parts.append(current_part)
            continue

        sub_parts, serial = split_and_move_parts(
            ffmpeg_path=ffmpeg_path,
            ffprobe_path=ffprobe_path,
            source_file=current_part,
            root_stem=root_stem,
            target_bytes=target_bytes,
            serial_start=serial,
        )
        current_part.unlink(missing_ok=True)
        pending_parts.extend(sub_parts)

    final_parts.sort(key=lambda path: path.name)
    logger.info("action=video_split_done file=%s parts=%s", video_file, len(final_parts))
    return final_parts


def run(input_dir: str, target_mb: int, ffmpeg_path: str, ffprobe_path: str) -> SplitRunResult:
    root_dir = Path(input_dir)
    target_bytes = target_mb * 1024 * 1024
    outputs: list[Path] = []
    failures: list[FailedItem] = []
    video_files = scan_video_files(root_dir)
    logger.info("action=task_start input_dir=%s target_mb=%s videos=%s", root_dir, target_mb, len(video_files))

    for video_file in video_files:
        if video_file.stat().st_size <= target_bytes:
            logger.debug("action=video_skipped file=%s size=%s", video_file, video_file.stat().st_size)
            continue
        try:
            outputs.extend(split_large_video(ffmpeg_path, ffprobe_path, video_file, target_bytes))
            video_file.unlink()
            logger.info("action=source_removed file=%s", video_file)
        except (OSError, RuntimeError, ValueError) as exc:
            logger.exception("action=video_failed file=%s", video_file)
            failures.append(FailedItem(video_file, str(exc)))

    logger.info("action=task_done outputs=%s failures=%s", len(outputs), len(failures))
    return SplitRunResult(outputs=outputs, failures=failures)
