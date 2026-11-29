from argparse import ArgumentParser

from streamlit_projects.core.ffmpeg import locate_tool
from streamlit_projects.core.logging import configure_logging, logging_run, new_run_id
from streamlit_projects.features.audio_converter.service import run


def main() -> None:
    configure_logging()
    parser = ArgumentParser(prog="audio-converter")
    parser.add_argument("input_dir", nargs="?", default=".")
    parser.add_argument("--source-exts", default="mp3,flac,aac,mp4,mov,mkv,mpeg,avi,m4a")
    parser.add_argument("--target-ext", default="wav")
    parser.add_argument("--ffmpeg", default="")
    args = parser.parse_args()

    with logging_run(new_run_id()):
        ffmpeg_path = args.ffmpeg or locate_tool("ffmpeg")
        result = run(
            args.input_dir,
            [ext.strip() for ext in args.source_exts.split(",") if ext.strip()],
            args.target_ext,
            ffmpeg_path,
        )

    print(f"输出文件数：{len(result.outputs)}")
    print(f"失败文件数：{len(result.failures)}")
    for item in result.failures:
        print(f"- {item.path}: {item.reason}")


if __name__ == "__main__":
    main()
