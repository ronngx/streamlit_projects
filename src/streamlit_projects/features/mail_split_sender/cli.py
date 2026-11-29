from argparse import ArgumentParser

from streamlit_projects.features.mail_split_sender.config import load_settings
from streamlit_projects.features.mail_split_sender.service import run
from streamlit_projects.core.logging import configure_logging, logging_run, new_run_id


def main() -> None:
    configure_logging()
    parser = ArgumentParser(prog="mail-split-sender")
    parser.add_argument("file_path")
    args = parser.parse_args()
    settings = load_settings()

    with logging_run(new_run_id()):
        result = run(
            args.file_path,
            settings.mail_config,
            settings.work_dir,
        )

    print(f"分卷数：{len(result.part_files)}")
    print(f"发送数：{len(result.sent_parts)}")
    print(f"失败数：{len(result.failures)}")


if __name__ == "__main__":
    main()
