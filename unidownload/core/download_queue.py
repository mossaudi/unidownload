import logging
from typing import Optional
from PyQt5.QtCore import QObject, pyqtSignal
from .worker import DownloadWorker
from .power import prevent_sleep

logger = logging.getLogger(__name__)


class DownloadManager(QObject):
    state_changed = pyqtSignal()
    queue_finished = pyqtSignal()

    def __init__(self, max_concurrent: int = 3, parent: Optional[QObject] = None):
        super().__init__(parent)
        self.active_workers: dict[str, DownloadWorker] = {}
        self.max_concurrent = max_concurrent
        self.stop_after_current = False
        self.queue_running = False
        self._pending: list[DownloadWorker] = []

    def enqueue(self, url: str, format_id: str, output_path: str, title: str) -> DownloadWorker:
        worker = DownloadWorker(url, format_id, output_path, title)
        worker.finished.connect(self._on_worker_finished)
        worker.error.connect(self._on_worker_error)
        self._pending.append(worker)
        return worker

    def re_enqueue(self, url: str, format_id: str, output_path: str, title: str) -> Optional[DownloadWorker]:
        if url in self.active_workers:
            logger.debug("URL already active, cannot re-enqueue: %s", url)
            return None
        if any(w.url == url for w in self._pending):
            logger.debug("URL already pending, cannot re-enqueue: %s", url)
            return None
        return self.enqueue(url, format_id, output_path, title)

    def process_queue(self) -> bool:
        if not self.queue_running:
            return False
        if self.stop_after_current:
            if len(self.active_workers) == 0:
                self.queue_running = False
                self.stop_after_current = False
                self.queue_finished.emit()
            return False
        started = False
        while len(self.active_workers) < self.max_concurrent and self._pending:
            worker = self._pending.pop(0)
            self.active_workers[worker.url] = worker
            worker.start()
            started = True
        if started:
            self.state_changed.emit()
        elif len(self.active_workers) == 0 and self.queue_running:
            self.queue_running = False
            self.queue_finished.emit()
        return started

    def stop_worker(self, url: str) -> None:
        worker = self.active_workers.get(url)
        if worker:
            worker.stop()

    def stop_all_immediate(self) -> None:
        self.queue_running = False
        self.stop_after_current = False
        for worker in list(self.active_workers.values()):
            worker.stop()
        self._pending.clear()
        self.state_changed.emit()

    def stop_gracefully(self) -> None:
        self.stop_after_current = True
        self.state_changed.emit()

    def resume(self) -> None:
        self.stop_after_current = False
        self.queue_running = True
        prevent_sleep()
        self.state_changed.emit()

    @property
    def active_count(self) -> int:
        return len(self.active_workers)

    @property
    def queued_count(self) -> int:
        return len(self._pending)

    def get_status_summary(self) -> str:
        active = self.active_count
        pending = self.queued_count
        if self.stop_after_current:
            status = "Stopping (Graceful)..."
        elif self.queue_running:
            status = "Running"
        elif active > 0:
            status = "Stopping (Force)..."
        elif pending == 0 and active == 0:
            status = "Finished"
        else:
            status = "Paused"
        return f"Active: {active} | Pending: {pending} | Status: {status}"

    def _cleanup_worker(self, url: str) -> None:
        if url in self.active_workers:
            del self.active_workers[url]
        self.state_changed.emit()

    def _on_worker_finished(self, message: str, success: bool, url: str) -> None:
        self._cleanup_worker(url)

    def _on_worker_error(self, message: str, url: str) -> None:
        self._cleanup_worker(url)
