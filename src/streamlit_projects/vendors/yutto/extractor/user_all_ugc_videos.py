from __future__ import annotations

import re
from typing import TYPE_CHECKING

from streamlit_projects.vendors.yutto.api.space import get_user_name, get_user_space_all_videos_avids
from streamlit_projects.vendors.yutto.api.ugc_video import get_ugc_video_list
from streamlit_projects.vendors.yutto.exceptions import NoAccessPermissionError, NotFoundError
from streamlit_projects.vendors.yutto.extractor._abc import BatchExtractor
from streamlit_projects.vendors.yutto.extractor.common import extract_ugc_video_data
from streamlit_projects.vendors.yutto.types import MId
from streamlit_projects.vendors.yutto.utils.asynclib import CoroutineWrapper
from streamlit_projects.vendors.yutto.utils.console.logger import Badge, Logger
from streamlit_projects.vendors.yutto.utils.fetcher import Fetcher, unwrap_fetch_result
from streamlit_projects.vendors.yutto.utils.filter import Filter

if TYPE_CHECKING:
    import httpx

    from streamlit_projects.vendors.yutto.api.ugc_video import UgcVideoListItem
    from streamlit_projects.vendors.yutto.types import EpisodeData, ExtractorOptions
    from streamlit_projects.vendors.yutto.utils.fetcher import FetcherContext


class UserAllUgcVideosExtractor(BatchExtractor):
    """UP 主个人空间全部投稿视频"""

    REGEX_SPACE = re.compile(r"https?://space\.bilibili\.com/(?P<mid>\d+)(/video)?")

    mid: MId

    def match(self, url: str) -> bool:
        if match_obj := self.REGEX_SPACE.match(url):
            self.mid = MId(match_obj.group("mid"))
            return True
        else:
            return False

    async def extract(
        self, ctx: FetcherContext, client: httpx.AsyncClient, options: ExtractorOptions
    ) -> list[CoroutineWrapper[EpisodeData | None] | None]:
        username = await get_user_name(ctx, client, self.mid)
        Logger.custom(username, Badge("UP 主投稿视频", fore="black", back="cyan"))

        ugc_video_info_list: list[tuple[UgcVideoListItem, str, int]] = []
        for avid in await get_user_space_all_videos_avids(
            ctx,
            client,
            self.mid,
            pubdate_filter=Filter.verify_timer,
            stop_before_timestamp=int(Filter.batch_filter_start_time.timestamp()),
        ):
            try:
                ugc_video_list = await get_ugc_video_list(ctx, client, avid)
                if not Filter.verify_timer(ugc_video_list["pubdate"]):
                    Logger.debug(f"因为发布时间为 {ugc_video_list['pubdate']}，跳过 {ugc_video_list['title']}")
                    continue
                unwrap_fetch_result(await Fetcher.touch_url(ctx, client, avid.to_url()))
                for ugc_video_item in ugc_video_list["pages"]:
                    ugc_video_info_list.append(
                        (
                            ugc_video_item,
                            ugc_video_list["title"],
                            ugc_video_list["pubdate"],
                        )
                    )
            except (NotFoundError, NoAccessPermissionError) as e:
                Logger.error(e.message)
                continue

        return [
            CoroutineWrapper(
                extract_ugc_video_data(
                    ctx,
                    client,
                    ugc_video_item["avid"],
                    ugc_video_item,
                    options,
                    {
                        "title": title,
                        "username": username,
                        "pubdate": pubdate,
                    },
                    "{username}的全部投稿视频/{title}/{name}",
                )
            )
            for ugc_video_item, title, pubdate in ugc_video_info_list
        ]
