import importlib
import logging
import pkgutil
import re
import threading
from typing import ClassVar, Optional
from ..extractors.base import SourceExtractor
from ..extractors.generic import GenericExtractor

logger = logging.getLogger(__name__)

_lock = threading.Lock()


class ExtractorRegistry:
    _extractors: ClassVar[list[type[SourceExtractor]]] = []
    _initialized: ClassVar[bool] = False

    @classmethod
    def initialize(cls) -> None:
        if cls._initialized:
            return
        with _lock:
            if cls._initialized:
                return
            import unidownload.extractors as pkg

        candidates: list[type[SourceExtractor]] = []
        for importer, modname, ispkg in pkgutil.iter_modules(pkg.__path__):
            if modname in ("base",):
                continue
            try:
                module = importlib.import_module(f"unidownload.extractors.{modname}")
                for name in dir(module):
                    obj = getattr(module, name)
                    if (
                        isinstance(obj, type)
                        and issubclass(obj, SourceExtractor)
                        and obj is not SourceExtractor
                        and getattr(obj, "_VALID_URL", None)
                    ):
                        candidates.append(obj)
                        logger.debug("Discovered extractor: %s", name)
            except Exception as e:
                logger.warning("Failed to load extractor '%s': %s", modname, e)

        candidates.sort(key=lambda c: len(c._VALID_URL) if c._VALID_URL else 0, reverse=True)
        cls._extractors = candidates
        cls._initialized = True
        logger.info("ExtractorRegistry initialized with %d extractors", len(candidates))

    @classmethod
    def list_extractors(cls) -> list[type[SourceExtractor]]:
        if not cls._initialized:
            cls.initialize()
        return list(cls._extractors)

    @classmethod
    def match(cls, url: str) -> SourceExtractor:
        if not cls._initialized:
            cls.initialize()
        for ex_cls in cls._extractors:
            if ex_cls._VALID_URL and re.match(ex_cls._VALID_URL, url):
                logger.debug("Matched extractor '%s' for URL", ex_cls._NAME)
                return ex_cls()
        logger.warning("No extractor matched URL: %s", url)
        return GenericExtractor()
