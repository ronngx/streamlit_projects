from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class FailedItem:
    path: Path
    reason: str


@dataclass
class SplitRunResult:
    outputs: list[Path]
    failures: list[FailedItem]

