from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class FailedItem:
    stage: str
    reason: str


@dataclass(frozen=True)
class BilibiliDownloadOptions:
    url: str
    output_dir: Path
    batch: bool = False
    episodes: str = "1~-1"
    with_section: bool = False
    video_quality: int = 127
    audio_quality: int = 30251
    num_workers: int = 8
    download_video: bool = True
    download_audio: bool = True
    download_danmaku: bool = True
    download_subtitle: bool = True
    download_cover: bool = True
    download_chapter_info: bool = True
    with_metadata: bool = False
    save_cover: bool = False
    overwrite: bool = False
    auth: str = ""
    auth_file: str = ""
    auth_profile: str = "default"
    proxy: str = "auto"
    tmp_dir: str = ""
    output_format: str = "infer"
    output_format_audio_only: str = "infer"
    danmaku_format: str = "ass"
    no_progress: bool = True
    no_color: bool = True
    login_strict: bool = False
    vip_strict: bool = False


@dataclass
class BilibiliDownloadResult:
    output_dir: Path
    outputs: list[Path]
    failures: list[FailedItem]

