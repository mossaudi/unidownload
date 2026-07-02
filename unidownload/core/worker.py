import os
import re
import threading
import logging
from typing import Final
from PyQt5.QtCore import QThread, pyqtSignal
from yt_dlp.utils import sanitize_filename

logger = logging.getLogger(__name__)

OUTPUT_EXTS: Final[list[str]] = ["mp4", "mkv", "webm", "m4a", "mp3", "opus", "wav", "flac"]


class WorkerStopError(Exception):
    pass


class DownloadWorker(QThread):
    progress = pyqtSignal(str, int, str, str, str)
    finished = pyqtSignal(str, bool, str)
    error = pyqtSignal(str, str)

    def __init__(self, url: str, format_id: str, output_path: str, title: str):
        super().__init__()
        self.url = url
        self.format_id = format_id
        self.output_path = output_path
        self.title = title
        self._stop_event = threading.Event()

    def set_title(self, new_title: str) -> None:
        self.title = new_title

    def stop(self) -> None:
        self._stop_event.set()

    @property
    def _is_running(self) -> bool:
        return not self._stop_event.is_set()

    def run(self) -> None:
        import yt_dlp

        clean_title = sanitize_filename(self.title)
        if not os.path.exists(self.output_path):
            try:
                os.makedirs(self.output_path, exist_ok=True)
            except Exception as e:
                self.error.emit(str(e), self.url)
                return

        out_tmpl = os.path.join(self.output_path, f"{clean_title}.%(ext)s")
        ydl_opts = {
            "format": self.format_id,
            "outtmpl": out_tmpl,
            "quiet": True,
            "no_warnings": True,
            "progress_hooks": [self.progress_hook],
            "ignoreerrors": True,
            "continuedl": True,
            "merge_output_format": "mp4",
        }
        try:
            if not self._is_running:
                return
            self.progress.emit(self.url, 0, "Starting...", "--:--", "Initializing")
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([self.url])
            if not self._is_running:
                self.finished.emit("Stopped", False, self.url)
                return
            base = os.path.join(self.output_path, clean_title)
            for ext in OUTPUT_EXTS:
                candidate = base + "." + ext
                if os.path.exists(candidate) and os.path.getsize(candidate) > 1024:
                    self.finished.emit("Completed", True, self.url)
                    return
            try:
                for fname in os.listdir(self.output_path):
                    if fname.startswith(clean_title + ".") and os.path.getsize(os.path.join(self.output_path, fname)) > 1024:
                        self.finished.emit("Completed", True, self.url)
                        return
            except OSError:
                pass
            self.error.emit("File missing / Merge failed", self.url)
        except WorkerStopError:
            self.finished.emit("Stopped", False, self.url)
        except Exception as e:
            logger.error("Download error for %s: %s", self.title, e)
            self.error.emit(str(e), self.url)

    _ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

    def progress_hook(self, d: dict) -> None:
        if not self._is_running:
            raise WorkerStopError()
        if d["status"] == "downloading":
            try:
                raw_pct = d.get("_percent_str", "0%")
                clean_pct = self._ANSI_RE.sub("", raw_pct).replace("%", "").strip()
                percent = int(float(clean_pct))
                speed = d.get("_speed_str", "N/A")
                eta = d.get("_eta_str", "N/A")
                self.progress.emit(self.url, percent, speed, eta, "Downloading")
            except Exception as e:
                logger.debug("Progress parse error for %s: %s", self.url, e)
        elif d["status"] == "finished":
            self.progress.emit(self.url, 99, "-", "-", "Processing/Merging")
