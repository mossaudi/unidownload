import logging
import os
import shutil
import pyperclip
from PyQt5.QtCore import QTimer, QSettings
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
    QLineEdit, QPushButton, QLabel, QFileDialog,
    QSpinBox, QMessageBox,
)
from .theme import DARK_STYLESHEET
from .input_tab import InputTab
from .downloads_tab import DownloadsTab
from .log_tab import LogTab
from ..core.download_queue import DownloadManager
from ..core.state_manager import AppStateManager
from ..core.power import prevent_sleep, allow_sleep
from ..utils.helpers import sanitize_filename

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("UniDownload")
        self.resize(1200, 800)
        self.setStyleSheet(DARK_STYLESHEET)

        self.settings = QSettings("UniDownload", "App")
        self.manager = DownloadManager(max_concurrent=3)
        self.state_manager = AppStateManager()

        self._check_ffmpeg()
        self.setup_ui()
        self._wire_signals()
        self._load_settings()

        QTimer.singleShot(100, self._load_state)

        self.clipboard_timer = QTimer(self)
        self.clipboard_timer.timeout.connect(self._check_clipboard)
        self.clipboard_timer.start(1000)

        self.queue_timer = QTimer(self)
        self.queue_timer.timeout.connect(self.manager.process_queue)
        self.queue_timer.start(1000)

        self.autosave_timer = QTimer(self)
        self.autosave_timer.timeout.connect(self._autosave)
        self.autosave_timer.start(5000)

        self._last_clipboard = ""

    def setup_ui(self) -> None:
        header = QHBoxLayout()
        self.parallel_spin = QSpinBox()
        self.parallel_spin.setRange(1, 10)
        self.parallel_spin.setValue(3)
        self.parallel_spin.setPrefix("Parallel: ")
        self.parallel_spin.valueChanged.connect(self._on_parallel_changed)
        header.addWidget(self.parallel_spin)

        header.addWidget(QLabel("Output:"))
        self.output_folder = QLineEdit()
        self.output_folder.setPlaceholderText("Select download folder...")
        self.output_folder.setReadOnly(True)
        header.addWidget(self.output_folder)
        self.browse_btn = QPushButton("Browse")
        self.browse_btn.clicked.connect(self._browse_folder)
        header.addWidget(self.browse_btn)
        header.addStretch()

        self.tabs = QTabWidget()
        self.input_tab = InputTab()
        self.downloads_tab = DownloadsTab(self.manager)
        self.log_tab = LogTab()
        self.tabs.addTab(self.input_tab, "Input")
        self.tabs.addTab(self.downloads_tab, "Downloads")
        self.tabs.addTab(self.log_tab, "Log")

        main_widget = QWidget()
        main_layout = QVBoxLayout(main_widget)
        main_layout.addLayout(header)
        main_layout.addWidget(self.tabs)
        self.setCentralWidget(main_widget)

        self.log_tab.attach_logger(logging.getLogger("unidownload"))

    def _wire_signals(self) -> None:
        self.input_tab.downloads_requested.connect(self._on_downloads_requested)
        self.manager.queue_finished.connect(self._on_queue_finished)

    def _on_downloads_requested(self, items: list[dict]) -> None:
        base_path = self.output_folder.text()
        if not base_path:
            QMessageBox.warning(self, "Warning", "Please select an output folder.")
            return

        for item in items:
            playlist_name = item.get("playlist_name", "Downloads")
            safe_name = sanitize_filename(playlist_name)
            save_path = os.path.join(base_path, safe_name)
            try:
                os.makedirs(save_path, exist_ok=True)
            except Exception as e:
                logger.warning("Cannot write to %s: %s. Using fallback.", save_path, e)
                import random
                save_path = os.path.join(
                    base_path, f"download_{random.randint(1000, 9999)}"
                )
                os.makedirs(save_path, exist_ok=True)

            self.downloads_tab.add_item(
                title=item["title"],
                url=item["url"],
                path=save_path,
                fmt=item["fmt"],
                playlist_name=playlist_name,
            )
            worker = self.manager.enqueue(
                url=item["url"],
                format_id=item["fmt"],
                output_path=save_path,
                title=item["title"],
            )
            worker.progress.connect(self.downloads_tab.update_progress)
            worker.finished.connect(self.downloads_tab.mark_finished)
            worker.error.connect(self.downloads_tab.mark_error)

        prevent_sleep()
        self.tabs.setCurrentIndex(1)

    def _on_queue_finished(self) -> None:
        allow_sleep()

    def _on_parallel_changed(self, value: int) -> None:
        self.manager.max_concurrent = value
        self.settings.setValue("parallel_count", value)

    def _browse_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Select Output Folder")
        if folder:
            self.output_folder.setText(folder)
            self.settings.setValue("output_path", folder)

    def _check_clipboard(self) -> None:
        try:
            text = pyperclip.paste()
            if text and text != self._last_clipboard:
                self._last_clipboard = text
                if "http://" in text or "https://" in text:
                    self.input_tab.url_input.setText(text)
        except Exception:
            pass

    def _load_settings(self) -> None:
        path = self.settings.value(
            "output_path",
            os.path.join(os.path.expanduser("~"), "Downloads", "UniDownload"),
        )
        self.output_folder.setText(path)
        count = self.settings.value("parallel_count", 3, type=int)
        self.parallel_spin.setValue(count)

    def _autosave(self) -> None:
        self.state_manager.save(self.input_tab.tree, self.downloads_tab.tree)

    def _load_state(self) -> None:
        self.state_manager.load(self.input_tab.tree, self.downloads_tab.tree)

    def _check_ffmpeg(self) -> None:
        if shutil.which("ffmpeg") is None and not os.path.exists("ffmpeg.exe"):
            QMessageBox.warning(
                self,
                "FFmpeg Missing",
                "FFmpeg is missing!\n"
                "Downloads may fail to merge.\n"
                "Please put 'ffmpeg.exe' in this folder or install it system-wide.",
            )

    def closeEvent(self, event) -> None:
        if self.manager.active_count > 0:
            reply = QMessageBox.question(
                self,
                "Confirm Exit",
                f"{self.manager.active_count} download(s) in progress. Exit anyway?",
                QMessageBox.Yes | QMessageBox.No,
            )
            if reply == QMessageBox.No:
                event.ignore()
                return
        self.manager.stop_all_immediate()
        allow_sleep()
        self.state_manager.save(self.input_tab.tree, self.downloads_tab.tree)
        self.settings.setValue("output_path", self.output_folder.text())
        event.accept()
