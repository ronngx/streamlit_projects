import tempfile
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

from streamlit_projects.ui.download import delete_source_files


class DownloadCleanupTest(unittest.TestCase):
    def test_deletes_sources_and_empty_directories_inside_root(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "downloads"
            source_dir = root / "author_123" / "images"
            source_dir.mkdir(parents=True)
            first = source_dir / "01.jpg"
            second = source_dir / "02.jpg"
            first.write_bytes(b"first")
            second.write_bytes(b"second")

            deleted, errors = delete_source_files([first, second], root)

            self.assertEqual(deleted, 2)
            self.assertEqual(errors, [])
            self.assertFalse(first.exists())
            self.assertFalse(second.exists())
            self.assertFalse((root / "author_123").exists())
            self.assertTrue(root.exists())

    def test_preserves_nonempty_parent_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "downloads"
            source_dir = root / "author_123"
            source_dir.mkdir(parents=True)
            downloaded = source_dir / "video.mp4"
            unrelated = source_dir / "keep.txt"
            downloaded.write_bytes(b"video")
            unrelated.write_text("keep")

            deleted, errors = delete_source_files([downloaded], root)

            self.assertEqual(deleted, 1)
            self.assertEqual(errors, [])
            self.assertTrue(source_dir.exists())
            self.assertTrue(unrelated.exists())

    def test_refuses_to_delete_outside_cleanup_root(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            root = base / "downloads"
            root.mkdir()
            outside = base / "outside.mp4"
            outside.write_bytes(b"outside")

            deleted, errors = delete_source_files([outside], root)

            self.assertEqual(deleted, 0)
            self.assertEqual(len(errors), 1)
            self.assertTrue(outside.exists())

    def test_download_button_click_deletes_server_source(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "downloads"
            root.mkdir()
            source = root / "video.mp4"
            source.write_bytes(b"video-data")
            app = AppTest.from_string(
                f"""
from pathlib import Path
from streamlit_projects.ui.download import render_auto_download, render_download_cleanup_status

source = Path({str(source)!r})
root = Path({str(root)!r})
render_download_cleanup_status()
if source.exists():
    render_auto_download([source], delete_after_download=True, cleanup_root=root)
"""
            ).run()

            self.assertTrue(source.exists())
            app.download_button[0].click().run()

            self.assertFalse(source.exists())
            self.assertEqual(app.success[0].value, "前端下载已触发，后台已删除 1 个服务器文件")


if __name__ == "__main__":
    unittest.main()
