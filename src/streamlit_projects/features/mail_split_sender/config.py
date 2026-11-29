from pathlib import Path
import tomllib

from streamlit_projects.core.paths import project_root
from streamlit_projects.features.mail_split_sender.models import MailConfig, MailSenderSettings


def get_config_path() -> Path:
    return project_root() / "config" / "mail_split_sender.toml"


def load_settings() -> MailSenderSettings:
    config_path = get_config_path()
    with open(config_path, "rb") as file:
        data = tomllib.load(file)
    mail = data["mail"]
    app = data["app"]
    work_dir = Path(app["work_dir"])
    resolved_work_dir = work_dir if work_dir.is_absolute() else project_root() / work_dir
    return MailSenderSettings(
        mail_config=MailConfig(
            sender=mail["sender"],
            password=mail["password"],
            receiver=mail["receiver"],
            smtp_server=mail["smtp_server"],
            smtp_port=mail["smtp_port"],
        ),
        work_dir=str(resolved_work_dir),
        config_path=config_path,
    )
