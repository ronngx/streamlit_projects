from pathlib import Path

VIDEO_EXTENSIONS = {
    ".mp4",
    ".mkv",
    ".mov",
    ".avi",
    ".flv",
    ".wmv",
    ".m4v",
    ".ts",
    ".webm",
    ".mpeg",
    ".mpg",
    ".3gp",
}


def is_video_file(path: Path) -> bool:
    return path.suffix.lower() in VIDEO_EXTENSIONS


def scan_video_files(root: Path) -> list[Path]:
    return [item for item in root.rglob("*") if item.is_file() and is_video_file(item)]

