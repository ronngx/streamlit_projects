from argparse import ArgumentParser

from streamlit_projects.features.douyin_downloader.service import run
from streamlit_projects.core.logging import configure_logging, logging_run, new_run_id


def main() -> None:
    configure_logging()
    parser = ArgumentParser(prog="douyin-downloader")
    parser.add_argument("share_text")
    parser.add_argument("--output-dir", default="downloads")
    args = parser.parse_args()

    with logging_run(new_run_id()):
        result = run(args.share_text, args.output_dir)
    print(f"下载数：{len(result.downloaded)}")
    print(f"失败数：{len(result.failures)}")
    for item in result.downloaded:
        print(f"- {item.kind}: {item.path}")
    for item in result.failures:
        print(f"! {item.stage}: {item.reason}")


if __name__ == "__main__":
    main()
