import logging
from typing import ClassVar
import yt_dlp
from .base import SourceExtractor, ExtractedMedia, build_format_list

logger = logging.getLogger(__name__)


class GenericExtractor(SourceExtractor):
    _VALID_URL: ClassVar[str] = r".*"
    _NAME: ClassVar[str] = "generic"

    def extract(self, url: str) -> ExtractedMedia:
        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "force_generic_extractor": True,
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
            title = info.get("title", "Media")
            children: list[ExtractedMedia] = []
            for entry in entries_raw:
                if not entry:
                    continue
                children.append(ExtractedMedia(
                    url=entry.get("url") or entry.get("webpage_url") or "",
                    title=entry.get("title", f"Item {entry.get('id', '')}"),
                    webpage_url=entry.get("webpage_url", url),
                    thumbnail=entry.get("thumbnail"),
                    duration=entry.get("duration"),
                    extractor="generic",
                ))
            return ExtractedMedia(
                url=url,
                title=title,
                webpage_url=url,
                is_playlist=True,
                entries=children,
                extractor="generic",
                original_info=info,
            )
        else:
            formats_raw = info.get("formats", [])
            fmt_list = build_format_list(formats_raw) if formats_raw else []
            return ExtractedMedia(
                url=info.get("url") or info.get("webpage_url") or url,
                title=info.get("title", "Media"),
                webpage_url=info.get("webpage_url", url),
                thumbnail=info.get("thumbnail"),
                duration=info.get("duration"),
                formats=fmt_list,
                is_playlist=False,
                extractor="generic",
                original_info=info,
            )
