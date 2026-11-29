from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DownloadItem:
    path: Path
    kind: str


@dataclass(frozen=True)
class FailedItem:
    stage: str
    reason: str


@dataclass
class DouyinDownloadResult:
    output_dir: Path
    downloaded: list[DownloadItem]
    failures: list[FailedItem]

