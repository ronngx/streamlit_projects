import json
import os
import re
import time
from contextlib import closing
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import requests

from streamlit_projects.features.douyin_downloader.models import DownloadItem, DouyinDownloadResult, FailedItem
from streamlit_projects.core.logging import get_logger
from streamlit_projects.core.paths import ensure_dir

logger = get_logger(__name__)


class DouyinDetailError(ValueError):
    pass


class DouyinDownloader:
    def __init__(self, output_dir: str, cookie: str | None = None):
        self.headers = {
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8",
            "accept-encoding": "gzip, deflate",
            "accept-language": "zh-CN,zh;q=0.9",
            "cache-control": "max-age=0",
            "upgrade-insecure-requests": "1",
            "user-agent": (
                "Mozilla/5.0 (iPhone; CPU iPhone OS 11_0 like Mac OS X) "
                "AppleWebKit/604.1.38 (KHTML, like Gecko) Version/11.0 "
                "Mobile/15A372 Safari/604.1"
            ),
        }
        self.cookie = (cookie if cookie is not None else os.getenv("DOUYIN_COOKIE", "")).strip()
        self.detail_headers = {
            "accept": "application/json, text/plain, */*",
            "accept-language": "zh-CN,zh;q=0.9",
            "referer": "https://www.douyin.com/",
            "user-agent": os.getenv(
                "DOUYIN_USER_AGENT",
                (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/140.0.0.0 Safari/537.36"
                ),
            ),
        }
        if self.cookie:
            self.detail_headers["cookie"] = self.cookie
        self.domain = {
            "www.douyin.com",
            "v.douyin.com",
            "www.snssdk.com",
            "www.amemv.com",
            "www.iesdouyin.com",
            "aweme.snssdk.com",
        }
        self.output_dir = ensure_dir(Path(output_dir))
        logger.info("action=downloader_init output_dir=%s cookie_configured=%s", self.output_dir, bool(self.cookie))

    def extract_share_url(self, raw_text: str) -> str:
        text = raw_text.strip()
        url_list = re.findall(r"https?://[^\s]+", text)
        if not url_list:
            return text
        for url in url_list:
            if urlparse(url).netloc in self.domain:
                return url.rstrip("，。！？；：、,.;:)]}'\"")
        return url_list[0].rstrip("，。！？；：、,.;:)]}'\"")

    def get_location(self, url: str) -> str:
        parsed = urlparse(url)
        logger.info("action=resolve_location_start netloc=%s path=%s", parsed.netloc, parsed.path)
        response = requests.get(url, headers=self.headers, allow_redirects=False, timeout=15)
        location = response.headers.get("Location", url)
        location_parsed = urlparse(location)
        logger.info(
            "action=resolve_location_done status=%s netloc=%s path=%s",
            response.status_code,
            location_parsed.netloc,
            location_parsed.path,
        )
        return location

    def sanitize_file_name(self, name: str, max_len: int = 80) -> str:
        safe_name = re.sub(r'[\\/:*?"<>|]', "", str(name).strip())
        safe_name = re.sub(r"[\x00-\x1f\x7f]", " ", safe_name)
        safe_name = re.sub(r"\s+", " ", safe_name).strip().rstrip(" .")
        if safe_name.upper() in {
            "CON", "PRN", "AUX", "NUL",
            "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
            "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
        }:
            safe_name = f"{safe_name}_file"
        return (safe_name or str(int(time.time())))[:max_len]

    def extract_router_data_json(self, html_text: str):
        anchor = "window._ROUTER_DATA = "
        anchor_pos = html_text.find(anchor)
        if anchor_pos == -1:
            return None
        json_start = html_text.find("{", anchor_pos)
        if json_start == -1:
            return None

        bracket_level = 0
        in_string = False
        escape_mode = False
        json_end = -1

        for idx in range(json_start, len(html_text)):
            ch = html_text[idx]
            if in_string:
                if escape_mode:
                    escape_mode = False
                elif ch == "\\":
                    escape_mode = True
                elif ch == '"':
                    in_string = False
                continue
            if ch == '"':
                in_string = True
            elif ch == "{":
                bracket_level += 1
            elif ch == "}":
                bracket_level -= 1
                if bracket_level == 0:
                    json_end = idx
                    break

        if json_end == -1:
            return None
        try:
            return json.loads(html_text[json_start : json_end + 1])
        except json.JSONDecodeError:
            return None

    def find_aweme_item_from_router_data(self, router_data):
        loader_data = router_data.get("loaderData", {})
        if not isinstance(loader_data, dict):
            return None
        for page_data in loader_data.values():
            if not isinstance(page_data, dict):
                continue
            video_info_res = page_data.get("videoInfoRes", {})
            if isinstance(video_info_res, dict):
                item_list = video_info_res.get("item_list", [])
                if isinstance(item_list, list) and item_list and isinstance(item_list[0], dict):
                    return item_list[0]
            item_struct = page_data.get("itemInfo", {}).get("itemStruct")
            if isinstance(item_struct, dict):
                return item_struct
        return None

    def get_aweme_item_from_share_page(self, share_url: str):
        parsed = urlparse(share_url)
        logger.info("action=share_page_fetch_start netloc=%s path=%s", parsed.netloc, parsed.path)
        response = requests.get(share_url, headers=self.headers, timeout=20)
        if response.status_code != 200:
            logger.warning("action=share_page_fetch_failed status=%s", response.status_code)
            return None
        router_data = self.extract_router_data_json(response.text)
        if not router_data:
            logger.warning("action=router_data_missing")
            return None
        item = self.find_aweme_item_from_router_data(router_data)
        logger.info("action=aweme_item_found found=%s", bool(item))
        return item

    def get_aweme_item_from_detail_api(self, aweme_id: str):
        if not self.cookie:
            raise DouyinDetailError("未配置抖音 Cookie，请设置 DOUYIN_COOKIE")

        logger.info("action=detail_api_fetch_start aweme_id=%s", aweme_id)
        try:
            response = requests.get(
                "https://www.douyin.com/aweme/v1/web/aweme/detail/",
                params={"aweme_id": aweme_id},
                headers=self.detail_headers,
                timeout=20,
            )
        except requests.RequestException as exc:
            raise DouyinDetailError("抖音作品详情接口连接失败") from exc

        logger.info(
            "action=detail_api_fetch_done aweme_id=%s status=%s size=%s",
            aweme_id,
            response.status_code,
            len(response.content),
        )
        if response.status_code != 200:
            raise DouyinDetailError(
                f"抖音作品详情请求失败（HTTP {response.status_code}），Cookie 已失效或触发风控"
            )
        if not response.content:
            raise DouyinDetailError("抖音作品详情接口返回空响应，Cookie 已失效或触发风控")

        try:
            data = response.json()
        except requests.exceptions.JSONDecodeError as exc:
            raise DouyinDetailError("抖音作品详情接口返回了无效数据，Cookie 已失效或触发风控") from exc
        if not isinstance(data, dict):
            raise DouyinDetailError("抖音作品详情接口返回了无效数据，Cookie 已失效或触发风控")

        item = data.get("aweme_detail")
        if isinstance(item, dict) and item:
            logger.info("action=detail_api_item_found aweme_id=%s", aweme_id)
            return item

        status_code = data.get("status_code")
        status_msg = data.get("status_msg")
        if status_code:
            raise DouyinDetailError(f"抖音作品详情接口拒绝请求（{status_code}：{status_msg or '未知原因'}）")
        raise DouyinDetailError("抖音作品详情接口未返回作品数据，作品不存在、无权访问或 Cookie 已失效")

    def get_single_aweme_item(self, share_url: str, aweme_id: str):
        detail_error = None
        if self.cookie:
            try:
                return self.get_aweme_item_from_detail_api(aweme_id), None
            except DouyinDetailError as exc:
                detail_error = str(exc)
                logger.warning("action=detail_api_item_missing aweme_id=%s reason=%s", aweme_id, detail_error)

        try:
            item = self.get_aweme_item_from_share_page(share_url)
        except requests.RequestException:
            logger.warning("action=share_page_fallback_failed aweme_id=%s", aweme_id)
            item = None
        if item:
            return item, None
        if detail_error:
            return None, detail_error
        return None, "未配置抖音 Cookie，请设置 DOUYIN_COOKIE"

    def choose_image_url(self, image_item):
        url_list = image_item.get("url_list", [])
        if isinstance(url_list, list) and url_list:
            return url_list[0]
        download_url_list = image_item.get("download_url_list", [])
        if isinstance(download_url_list, list) and download_url_list:
            return download_url_list[0]
        return None

    def guess_ext_from_url(self, url: str, default_ext: str) -> str:
        path = urlparse(url).path.lower()
        for ext in [".mp4", ".webp", ".jpg", ".jpeg", ".png", ".gif", ".mp3", ".m4a"]:
            if path.endswith(ext):
                return ext
        return default_ext

    def download_file_by_url(self, file_url: str, file_path: Path) -> bool:
        parsed = urlparse(file_url)
        logger.info("action=file_download_start netloc=%s path=%s output=%s", parsed.netloc, parsed.path, file_path)
        with closing(requests.get(file_url, headers=self.headers, stream=True, timeout=30)) as response:
            if response.status_code != 200:
                logger.warning("action=file_download_failed status=%s output=%s", response.status_code, file_path)
                return False
            with open(file_path, "wb") as file:
                for chunk in response.iter_content(chunk_size=1024):
                    if chunk:
                        file.write(chunk)
                        file.flush()
        logger.info("action=file_download_done output=%s size=%s", file_path, file_path.stat().st_size)
        return True

    def download_single_aweme(self, share_url: str, fallback_aweme_id: str) -> tuple[list[DownloadItem], list[FailedItem]]:
        logger.info("action=single_aweme_start fallback_aweme_id=%s", fallback_aweme_id)
        item, failure_reason = self.get_single_aweme_item(share_url, fallback_aweme_id)
        if not item:
            logger.warning("action=single_aweme_empty fallback_aweme_id=%s", fallback_aweme_id)
            return [], [FailedItem("parse", failure_reason)]

        aweme_id = str(item.get("aweme_id") or fallback_aweme_id)
        author_name = self.sanitize_file_name(item.get("author", {}).get("nickname", "unknown_author"), max_len=40)
        desc = self.sanitize_file_name(item.get("desc", aweme_id), max_len=80)
        save_dir = ensure_dir(self.output_dir / f"{author_name}_{aweme_id}")
        downloaded: list[DownloadItem] = []
        failures: list[FailedItem] = []
        logger.info("action=single_aweme_parsed aweme_id=%s save_dir=%s", aweme_id, save_dir)

        images = item.get("images", [])
        video_duration = item.get("video", {}).get("duration", 0)
        is_image_post = isinstance(images, list) and len(images) > 0 and (item.get("aweme_type") == 2 or video_duration == 0)

        if not is_image_post:
            video = item.get("video", {})
            play_addr = video.get("play_addr", {})
            video_uri = play_addr.get("uri", "")
            video_url = ""
            if isinstance(video_uri, str) and video_uri.startswith(("http://", "https://")):
                video_url = video_uri
            elif isinstance(video_uri, str) and video_uri:
                video_url = f"https://www.douyin.com/aweme/v1/play/?video_id={video_uri}"
            if not video_url:
                play_url_list = play_addr.get("url_list", [])
                if isinstance(play_url_list, list) and play_url_list:
                    video_url = play_url_list[0].replace("/playwm/", "/play/")
            if video_url:
                video_path = save_dir / f"{desc}{self.guess_ext_from_url(video_url, '.mp4')}"
                if self.download_file_by_url(video_url, video_path):
                    downloaded.append(DownloadItem(path=video_path, kind="video"))
                else:
                    failures.append(FailedItem("download", f"视频下载失败：{video_path.name}"))

        if isinstance(images, list) and images:
            image_dir = ensure_dir(save_dir / "images")
            for idx, image_item in enumerate(images, 1):
                if not isinstance(image_item, dict):
                    continue
                image_url = self.choose_image_url(image_item)
                if not image_url:
                    continue
                image_path = image_dir / f"{idx:02d}{self.guess_ext_from_url(image_url, '.jpg')}"
                if self.download_file_by_url(image_url, image_path):
                    downloaded.append(DownloadItem(path=image_path, kind="image"))
                else:
                    failures.append(FailedItem("download", f"图片下载失败：{image_path.name}"))

        if not downloaded and not failures:
            failures.append(FailedItem("parse", "作品数据中未找到可下载的视频或图片"))

        logger.info(
            "action=single_aweme_done aweme_id=%s downloaded=%s failures=%s",
            aweme_id,
            len(downloaded),
            len(failures),
        )
        return downloaded, failures

    def get_uid_from_share_query(self, url: str):
        query_dict = parse_qs(urlparse(url).query)
        activity_info_raw = query_dict.get("activity_info", [""])[0]
        if not activity_info_raw:
            return False
        activity_info = json.loads(activity_info_raw)
        for key in ["social_author_id", "social_share_user_id"]:
            uid = activity_info.get(key, "")
            if isinstance(uid, str) and uid.isdigit():
                return uid
        return False

    def get_uid(self, url: str):
        response = requests.get(url, headers=self.headers, timeout=20)
        if response.status_code != 200:
            return False
        uid = re.findall(r'uid?: \"(\d*)\"', response.text)
        return uid[0] if uid else False

    def get_user_data(self, uid: str):
        logger.info("action=user_data_start uid=%s", uid)
        url = f"https://www.douyin.com/aweme/v1/aweme/favorite/?user_id={uid}&max_cursor=0&count=35"
        response = requests.get(url, headers=self.headers, timeout=20)
        data = response.json()
        if "status_code" not in data or not data.get("aweme_list"):
            logger.warning("action=user_data_empty uid=%s status=%s", uid, data.get("status_code"))
            return []
        nickname = data["aweme_list"][0]["author"]["nickname"]
        user_dir = ensure_dir(self.output_dir / self.sanitize_file_name(nickname, max_len=40))
        downloaded: list[DownloadItem] = []
        for item in data["aweme_list"]:
            if "video" not in item:
                continue
            if nickname != item["author"]["nickname"]:
                break
            video_id = item["video"]["play_addr"]["uri"]
            video_name = self.sanitize_file_name(item["desc"] or video_id)
            path = user_dir / f"{video_name}.mp4"
            if path.exists():
                logger.info("action=user_video_skipped path=%s", path)
                continue
            self.download(video_id, path)
            downloaded.append(DownloadItem(path=path, kind="video"))
        logger.info("action=user_data_done uid=%s downloaded=%s", uid, len(downloaded))
        return downloaded

    def download(self, vid: str, path: Path):
        time.sleep(1)
        url = f"https://aweme.snssdk.com/aweme/v1/play/?video_id={vid}&line=0"
        logger.info("action=video_download_start video_id=%s output=%s", vid, path)
        with closing(requests.get(url, headers=self.headers, stream=True, timeout=30)) as response:
            if response.status_code == 200:
                with open(path, "wb") as file:
                    for data in response.iter_content(chunk_size=1024):
                        if data:
                            file.write(data)
                            file.flush()
                logger.info("action=video_download_done video_id=%s output=%s size=%s", vid, path, path.stat().st_size)
            else:
                logger.warning("action=video_download_failed video_id=%s status=%s", vid, response.status_code)

    def run(self, raw_share_text: str) -> DouyinDownloadResult:
        downloaded: list[DownloadItem] = []
        failures: list[FailedItem] = []
        share_url = self.extract_share_url(raw_share_text)
        logger.info("action=task_start")
        try:
            share_url = self.get_location(share_url)
            parsed = urlparse(share_url)
            logger.info("action=link_resolved netloc=%s path=%s", parsed.netloc, parsed.path)
            if parsed.scheme not in {"http", "https"} or parsed.netloc not in self.domain:
                logger.warning("action=parse_failed reason=not_douyin_link netloc=%s", parsed.netloc)
                return DouyinDownloadResult(self.output_dir, downloaded, [FailedItem("parse", "链接不是抖音分享链接")])

            item_id_match = re.findall(r"/share/(?:video|note)/(\d+)", parsed.path)
            if item_id_match:
                single_downloaded, single_failures = self.download_single_aweme(share_url, item_id_match[0])
                downloaded.extend(single_downloaded)
                failures.extend(single_failures)
                logger.info("action=task_done mode=single downloaded=%s failures=%s", len(downloaded), len(failures))
                return DouyinDownloadResult(self.output_dir, downloaded, failures)

            uid = re.findall(r"/share/user/(\d+)", parsed.path)
            if uid:
                downloaded.extend(self.get_user_data(uid[0]))
                logger.info("action=task_done mode=user_path downloaded=%s failures=%s", len(downloaded), len(failures))
                return DouyinDownloadResult(self.output_dir, downloaded, failures)

            uid_from_query = self.get_uid_from_share_query(share_url)
            if uid_from_query:
                downloaded.extend(self.get_user_data(uid_from_query))
                logger.info("action=task_done mode=user_query downloaded=%s failures=%s", len(downloaded), len(failures))
                return DouyinDownloadResult(self.output_dir, downloaded, failures)

            uid = self.get_uid(share_url)
            if uid:
                downloaded.extend(self.get_user_data(uid))
                logger.info("action=task_done mode=user_html downloaded=%s failures=%s", len(downloaded), len(failures))
                return DouyinDownloadResult(self.output_dir, downloaded, failures)

            logger.warning("action=parse_failed reason=unknown_link_type")
            return DouyinDownloadResult(self.output_dir, downloaded, [FailedItem("parse", "无法识别链接类型")])
        except (OSError, ValueError, KeyError, requests.RequestException, json.JSONDecodeError) as exc:
            logger.exception("action=task_failed")
            failures.append(FailedItem("run", str(exc)))
            return DouyinDownloadResult(self.output_dir, downloaded, failures)


def run(raw_share_text: str, output_dir: str, cookie: str | None = None) -> DouyinDownloadResult:
    return DouyinDownloader(output_dir, cookie=cookie).run(raw_share_text)
