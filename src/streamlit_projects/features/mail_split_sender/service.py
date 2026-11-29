from email.message import EmailMessage
from email.utils import formatdate
from pathlib import Path
import shutil
import smtplib
import ssl
import zipfile

from streamlit_projects.features.mail_split_sender.models import FailedItem, MailConfig, MailSplitResult, SentPart
from streamlit_projects.core.logging import get_logger
from streamlit_projects.core.paths import ensure_dir

PART_SIZE_MB = 9.5
PART_SIZE_BYTES = int(PART_SIZE_MB * 1024 * 1024)

logger = get_logger(__name__)


def format_size(size_bytes: int) -> str:
    units = ["B", "KB", "MB", "GB"]
    size_value = float(size_bytes)
    unit_index = 0
    while size_value >= 1024 and unit_index < len(units) - 1:
        size_value /= 1024
        unit_index += 1
    return f"{size_value:.2f}{units[unit_index]}"


def compress_to_zip(file_path: Path, zip_path: Path) -> None:
    logger.info("action=zip_start source=%s output=%s size=%s", file_path, zip_path, file_path.stat().st_size)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zip_file:
        zip_file.write(file_path, arcname=file_path.name)
    logger.info("action=zip_done output=%s size=%s", zip_path, zip_path.stat().st_size)


def split_zip(zip_path: Path, base_name: str, temp_dir: Path) -> list[Path]:
    part_files: list[Path] = []
    logger.info("action=split_zip_start zip=%s part_size=%s", zip_path, PART_SIZE_BYTES)
    with open(zip_path, "rb") as zip_file:
        part_index = 1
        while True:
            chunk = zip_file.read(PART_SIZE_BYTES)
            if not chunk:
                break
            part_path = temp_dir / f"{base_name}.zip.part{part_index:03d}"
            with open(part_path, "wb") as part_file:
                part_file.write(chunk)
            part_files.append(part_path)
            logger.info("action=mail_part_created part=%s size=%s", part_path, part_path.stat().st_size)
            part_index += 1
    logger.info("action=split_zip_done parts=%s", len(part_files))
    return part_files


def send_parts(part_files: list[Path], mail_config: MailConfig, base_name: str) -> list[SentPart]:
    sent_parts: list[SentPart] = []
    ssl_context = ssl.create_default_context()
    logger.info(
        "action=smtp_connect server=%s port=%s sender=%s receiver=%s parts=%s",
        mail_config.smtp_server,
        mail_config.smtp_port,
        mail_config.sender,
        mail_config.receiver,
        len(part_files),
    )
    with smtplib.SMTP_SSL(mail_config.smtp_server, mail_config.smtp_port, context=ssl_context) as smtp:
        smtp.login(mail_config.sender, mail_config.password)
        total = len(part_files)
        for idx, part_path in enumerate(part_files, start=1):
            logger.info("action=mail_send_start part=%s index=%s total=%s", part_path, idx, total)
            message = EmailMessage()
            message["From"] = mail_config.sender
            message["To"] = mail_config.receiver
            message["Date"] = formatdate(localtime=True)
            message["Subject"] = f"分卷邮件：{base_name} ({idx}/{total})"
            message.set_content(f"这是分卷文件 {idx}/{total}，请在全部接收后合并。")
            with open(part_path, "rb") as part_file:
                message.add_attachment(
                    part_file.read(),
                    maintype="application",
                    subtype="octet-stream",
                    filename=part_path.name,
                )
            smtp.send_message(message)
            sent_parts.append(SentPart(path=part_path, index=idx, total=total))
            logger.info("action=mail_send_done part=%s index=%s total=%s", part_path, idx, total)
    return sent_parts


def cleanup(temp_dir: Path) -> None:
    shutil.rmtree(temp_dir, ignore_errors=True)


def run(file_path: str, mail_config: MailConfig, work_dir: str) -> MailSplitResult:
    source_path = Path(file_path)
    work_root = ensure_dir(Path(work_dir))
    temp_dir = ensure_dir(work_root / "temp_parts" / source_path.stem)
    zip_path = temp_dir / f"{source_path.stem}.zip"
    part_files: list[Path] = []
    sent_parts: list[SentPart] = []
    failures: list[FailedItem] = []
    logger.info("action=task_start source=%s work_dir=%s", source_path, work_root)

    try:
        compress_to_zip(source_path, zip_path)
        part_files = split_zip(zip_path, source_path.stem, temp_dir)
        sent_parts = send_parts(part_files, mail_config, source_path.stem)
        logger.info("action=task_done parts=%s sent=%s failures=%s", len(part_files), len(sent_parts), len(failures))
        return MailSplitResult(zip_path=zip_path, part_files=part_files, sent_parts=sent_parts, failures=failures)
    except (OSError, smtplib.SMTPException, ssl.SSLError, zipfile.BadZipFile) as exc:
        logger.exception("action=task_failed source=%s", source_path)
        failures.append(FailedItem(stage="run", reason=str(exc)))
        return MailSplitResult(zip_path=zip_path, part_files=part_files, sent_parts=sent_parts, failures=failures)
    finally:
        cleanup(temp_dir)
        logger.info("action=temp_cleaned temp_dir=%s", temp_dir)
