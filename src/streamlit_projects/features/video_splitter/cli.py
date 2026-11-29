from argparse import ArgumentParser

from streamlit_projects.core.ffmpeg import locate_tool
from streamlit_projects.core.logging import configure_logging, logging_run, new_run_id
from streamlit_projects.features.video_splitter.service import run


def main() -> None:
    configure_logging()
    parser = ArgumentParser(prog="video-splitter")
    parser.add_argument("input_dir", nargs="?", default=".")
    parser.add_argument("--target-mb", type=int, default=100)
    parser.add_argument("--ffmpeg", default="")
    parser.add_argument("--ffprobe", default="")
    args = parser.parse_args()

    with logging_run(new_run_id()):
        ffmpeg_path = args.ffmpeg or locate_tool("ffmpeg")
        ffprobe_path = args.ffprobe or locate_tool("ffprobe")
        result = run(args.input_dir, args.target_mb, ffmpeg_path, ffprobe_path)

    print(f"输出文件数：{len(result.outputs)}")
    print(f"失败文件数：{len(result.failures)}")
    for item in result.failures:
        print(f"- {item.path}: {item.reason}")


if __name__ == "__main__":
    main()
