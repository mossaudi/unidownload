import logging
from typing import ClassVar
import yt_dlp
from .base import SourceExtractor, ExtractedMedia, build_format_list

logger = logging.getLogger(__name__)


class YouTubeExtractor(SourceExtractor):
    _VALID_URL: ClassVar[str] = (
        r"(?:https?://)?(?:www\.)?(?:youtube\.com|youtu\.be)/"
    )
    _NAME: ClassVar[str] = "youtube"

    def extract(self, url: str) -> ExtractedMedia:
        ydl_opts = {
            "quiet": True,
            "extract_flat": True,
            "no_warnings": True,
            "ignoreerrors": True,
            "socket_timeout": 30,
            "retries": 3,
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            if not info:
                raise ValueError("No information extracted from URL")

        if "entries" in info:
            entries_raw = list(info["entries"])
            playlist_title = info.get("title", "Playlist")
            children: list[ExtractedMedia] = []
            for entry in entries_raw:
                if not entry:
                    continue
                vid_url = (
                    entry.get("url")
                    or entry.get("webpage_url")
                    or f"https://www.youtube.com/watch?v={entry.get('id')}"
                )
                children.append(ExtractedMedia(
                    url=vid_url,
                    title=entry.get("title", f"Video {entry.get('id', '')}"),
                    webpage_url=vid_url,
                    thumbnail=entry.get("thumbnail"),
                    duration=entry.get("duration"),
                    extractor="youtube",
                ))
            return ExtractedMedia(
                url=url,
                title=playlist_title,
                webpage_url=url,
                is_playlist=True,
                entries=children,
                extractor="youtube",
                original_info=info,
            )
        else:
            formats_raw = info.get("formats", [])
            fmt_list = build_format_list(formats_raw) if formats_raw else []
            return ExtractedMedia(
                url=info.get("url") or info.get("webpage_url") or url,
                title=info.get("title", "Video"),
                webpage_url=info.get("webpage_url", url),
                thumbnail=info.get("thumbnail"),
                duration=info.get("duration"),
                formats=fmt_list,
                is_playlist=False,
                extractor="youtube",
                original_info=info,
            )


