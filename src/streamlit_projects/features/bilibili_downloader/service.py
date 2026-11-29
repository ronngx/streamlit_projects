from pathlib import Path

from streamlit_projects.features.bilibili_downloader.models import BilibiliDownloadOptions, BilibiliDownloadResult, FailedItem
from streamlit_projects.core.logging import get_logger
from streamlit_projects.core.paths import ensure_dir
from streamlit_projects.vendors.yutto.__main__ import flatten_args, run_download
from streamlit_projects.vendors.yutto.cli.cli import cli, handle_default_subcommand
from streamlit_projects.vendors.yutto.utils.fetcher import FetcherContext
from streamlit_projects.vendors.yutto.validator import initial_validation

logger = get_logger(__name__)


def scan_files(root_dir: Path) -> set[Path]:
    return {path for path in root_dir.rglob("*") if path.is_file()}


def append_flag(argv: list[str], enabled: bool, flag: str) -> None:
    if enabled:
        argv.append(flag)


def append_option(argv: list[str], value: str, flag: str) -> None:
    if value:
        argv.extend([flag, value])


def build_yutto_argv(options: BilibiliDownloadOptions) -> list[str]:
    argv = [
        "download",
        options.url,
        "--dir",
        str(options.output_dir),
        "--episodes",
        options.episodes,
        "--video-quality",
        str(options.video_quality),
        "--audio-quality",
        str(options.audio_quality),
        "--num-workers",
        str(options.num_workers),
        "--output-format",
        options.output_format,
        "--output-format-audio-only",
        options.output_format_audio_only,
        "--danmaku-format",
        options.danmaku_format,
        "--proxy",
        options.proxy,
        "--auth-profile",
        options.auth_profile,
    ]

    append_flag(argv, options.batch, "--batch")
    append_flag(argv, options.with_section, "--with-section")
    append_flag(argv, not options.download_audio, "--video-only")
    append_flag(argv, not options.download_video, "--audio-only")
    append_flag(argv, not options.download_danmaku, "--no-danmaku")
    append_flag(argv, not options.download_subtitle, "--no-subtitle")
    append_flag(argv, not options.download_cover, "--no-cover")
    append_flag(argv, not options.download_chapter_info, "--no-chapter-info")
    append_flag(argv, options.with_metadata, "--with-metadata")
    append_flag(argv, options.save_cover, "--save-cover")
    append_flag(argv, options.overwrite, "--overwrite")
    append_flag(argv, options.no_progress, "--no-progress")
    append_flag(argv, options.no_color, "--no-color")
    append_flag(argv, options.login_strict, "--login-strict")
    append_flag(argv, options.vip_strict, "--vip-strict")
    append_option(argv, options.auth, "--auth")
    append_option(argv, options.auth_file, "--auth-file")
    append_option(argv, options.tmp_dir, "--tmp-dir")
    return argv


def run_with_options(options: BilibiliDownloadOptions) -> BilibiliDownloadResult:
    output_dir = ensure_dir(options.output_dir)
    before_files = scan_files(output_dir)
    parser = cli()
    logger.info("action=bilibili_download_start output_dir=%s url=%s", output_dir, options.url)

    try:
        args = parser.parse_args(handle_default_subcommand(build_yutto_argv(options)))
        ctx = FetcherContext()
        initial_validation(ctx, args)
        args_list = flatten_args(args, parser)
        run_download(ctx, args_list)
    except SystemExit as exc:
        logger.warning("action=bilibili_download_failed code=%s", exc.code)
        return BilibiliDownloadResult(output_dir, [], [FailedItem("yutto", f"下载失败，退出码：{exc.code}")])

    after_files = scan_files(output_dir)
    outputs = sorted(after_files - before_files)
    logger.info("action=bilibili_download_done outputs=%s", len(outputs))
    return BilibiliDownloadResult(output_dir, outputs, [])


def run(
    url: str,
    output_dir: str,
    batch: bool = False,
    episodes: str = "1~-1",
    video_quality: int = 127,
    audio_quality: int = 30251,
    auth: str = "",
    auth_file: str = "",
) -> BilibiliDownloadResult:
    return run_with_options(
        BilibiliDownloadOptions(
            url=url,
            output_dir=Path(output_dir),
            batch=batch,
            episodes=episodes,
            video_quality=video_quality,
            audio_quality=audio_quality,
            auth=auth,
            auth_file=auth_file,
        )
    )
