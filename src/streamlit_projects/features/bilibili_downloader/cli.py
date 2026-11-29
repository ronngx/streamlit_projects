from argparse import ArgumentParser
from pathlib import Path

from streamlit_projects.features.bilibili_downloader.models import BilibiliDownloadOptions
from streamlit_projects.features.bilibili_downloader.service import run_with_options
from streamlit_projects.core.logging import configure_logging, logging_run, new_run_id


def main() -> None:
    configure_logging()
    parser = ArgumentParser(prog="bilibili-downloader")
    parser.add_argument("url")
    parser.add_argument("--output-dir", default="downloads")
    parser.add_argument("-b", "--batch", action="store_true")
    parser.add_argument("-p", "--episodes", default="1~-1")
    parser.add_argument("--video-quality", type=int, default=127)
    parser.add_argument("--audio-quality", type=int, default=30251)
    parser.add_argument("--num-workers", type=int, default=8)
    parser.add_argument("--auth", default="")
    parser.add_argument("--auth-file", default="")
    parser.add_argument("--auth-profile", default="default")
    parser.add_argument("--proxy", default="auto")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--audio-only", action="store_true")
    parser.add_argument("--video-only", action="store_true")
    parser.add_argument("--no-danmaku", action="store_true")
    parser.add_argument("--no-subtitle", action="store_true")
    parser.add_argument("--no-cover", action="store_true")
    parser.add_argument("--with-metadata", action="store_true")
    args = parser.parse_args()

    options = BilibiliDownloadOptions(
        url=args.url,
        output_dir=Path(args.output_dir),
        batch=args.batch,
        episodes=args.episodes,
        video_quality=args.video_quality,
        audio_quality=args.audio_quality,
        num_workers=args.num_workers,
        download_video=not args.audio_only,
        download_audio=not args.video_only,
        download_danmaku=not args.no_danmaku,
        download_subtitle=not args.no_subtitle,
        download_cover=not args.no_cover,
        with_metadata=args.with_metadata,
        overwrite=args.overwrite,
        auth=args.auth,
        auth_file=args.auth_file,
        auth_profile=args.auth_profile,
        proxy=args.proxy,
    )

    with logging_run(new_run_id()):
        result = run_with_options(options)

    print(f"新增文件数：{len(result.outputs)}")
    print(f"失败数：{len(result.failures)}")
    for item in result.outputs:
        print(f"- {item}")
    for item in result.failures:
        print(f"! {item.stage}: {item.reason}")


if __name__ == "__main__":
    main()

