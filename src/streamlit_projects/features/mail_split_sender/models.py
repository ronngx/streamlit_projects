from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class MailConfig:
    sender: str
    password: str
    receiver: str
    smtp_server: str
    smtp_port: int


@dataclass(frozen=True)
class MailSenderSettings:
    mail_config: MailConfig
    work_dir: str
    config_path: Path


@dataclass(frozen=True)
class SentPart:
    path: Path
    index: int
    total: int


@dataclass(frozen=True)
class FailedItem:
    stage: str
    reason: str


@dataclass
class MailSplitResult:
    zip_path: Path
    part_files: list[Path]
    sent_parts: list[SentPart]
    failures: list[FailedItem]
