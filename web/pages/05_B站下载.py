from pathlib import Path
import sys

src_dir = Path(__file__).resolve().parents[2] / "src"
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from streamlit_projects.features.bilibili_downloader.page import render

render()

