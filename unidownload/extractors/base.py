from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import ClassVar, Optional


@dataclass
class FormatInfo:
    format_id: str
    height: Optional[int] = None
    ext: str = ""
    filesize: Optional[int] = None
    vcodec: Optional[str] = None
    acodec: Optional[str] = None
    note: str = ""


@dataclass
class ExtractedMedia:
    url: str
    title: str
    webpage_url: str = ""
    thumbnail: Optional[str] = None
    duration: Optional[int] = None
    formats: list[FormatInfo] = field(default_factory=list)
    is_playlist: bool = False
    entries: Optional[list["ExtractedMedia"]] = None
    extractor: str = "generic"
    original_info: dict = field(default_factory=dict)


def build_format_list(raw_formats: list[dict]) -> list[FormatInfo]:
    result = []
    for f in raw_formats:
        format_id = f.get("format_id", "")
        height = f.get("height")
        ext = f.get("ext", "")
        filesize = f.get("filesize") or f.get("filesize_approx")
        vcodec = f.get("vcodec")
        acodec = f.get("acodec")
        note = f.get("format_note", "")
        if vcodec == "none":
            vcodec = None
        if acodec == "none":
            acodec = None
        result.append(FormatInfo(
            format_id=format_id,
            height=height,
            ext=ext,
            filesize=filesize,
            vcodec=vcodec,
            acodec=acodec,
            note=note,
        ))
    return result


class SourceExtractor(ABC):
    _VALID_URL: ClassVar[str] = ""
    _NAME: ClassVar[str] = "generic"

    @abstractmethod
    def extract(self, url: str) -> ExtractedMedia:
        ...
