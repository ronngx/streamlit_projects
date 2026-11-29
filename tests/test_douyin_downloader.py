import json
import tempfile
import unittest
from unittest.mock import Mock, patch

from streamlit_projects.features.douyin_downloader.service import DouyinDetailError, DouyinDownloader


class DouyinDownloaderTest(unittest.TestCase):
    def make_downloader(self, cookie: str = "test-cookie"):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        return DouyinDownloader(temp_dir.name, cookie=cookie)

    def make_response(self, payload: dict | None = None, status_code: int = 200, content: bytes | None = None):
        response = Mock()
        response.status_code = status_code
        response.content = content if content is not None else json.dumps(payload).encode()
        response.json.return_value = payload
        return response

    def test_detail_api_returns_aweme_detail(self):
        downloader = self.make_downloader()
        item = {"aweme_id": "7675204128951600762", "video": {"duration": 1000}}
        response = self.make_response({"status_code": 0, "aweme_detail": item})

        with patch("streamlit_projects.features.douyin_downloader.service.requests.get", return_value=response) as get:
            result = downloader.get_aweme_item_from_detail_api(item["aweme_id"])

        self.assertEqual(result, item)
        self.assertEqual(get.call_args.kwargs["params"], {"aweme_id": item["aweme_id"]})
        self.assertEqual(get.call_args.kwargs["headers"]["cookie"], "test-cookie")

    def test_detail_api_reports_empty_response_as_cookie_failure(self):
        downloader = self.make_downloader()
        response = self.make_response(content=b"")

        with patch("streamlit_projects.features.douyin_downloader.service.requests.get", return_value=response):
            with self.assertRaisesRegex(DouyinDetailError, "Cookie 已失效或触发风控"):
                downloader.get_aweme_item_from_detail_api("7675204128951600762")

    def test_legacy_share_page_is_used_without_cookie(self):
        downloader = self.make_downloader(cookie="")
        item = {"aweme_id": "7675204128951600762"}
        downloader.get_aweme_item_from_share_page = Mock(return_value=item)

        result, failure = downloader.get_single_aweme_item("https://example.test/share/video/1", item["aweme_id"])

        self.assertEqual(result, item)
        self.assertIsNone(failure)

    def test_missing_cookie_has_clear_failure(self):
        downloader = self.make_downloader(cookie="")
        downloader.get_aweme_item_from_share_page = Mock(return_value=None)

        item, failure = downloader.get_single_aweme_item(
            "https://www.iesdouyin.com/share/video/7675204128951600762/",
            "7675204128951600762",
        )

        self.assertIsNone(item)
        self.assertEqual(failure, "未配置抖音 Cookie，请设置 DOUYIN_COOKIE")

    def test_parsed_item_without_media_has_clear_failure(self):
        downloader = self.make_downloader()
        downloader.get_single_aweme_item = Mock(
            return_value=({"aweme_id": "7675204128951600762", "author": {}, "video": {}}, None)
        )

        downloaded, failures = downloader.download_single_aweme(
            "https://www.iesdouyin.com/share/video/7675204128951600762/",
            "7675204128951600762",
        )

        self.assertEqual(downloaded, [])
        self.assertEqual([(item.stage, item.reason) for item in failures], [
            ("parse", "作品数据中未找到可下载的视频或图片")
        ])


if __name__ == "__main__":
    unittest.main()
