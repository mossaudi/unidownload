import logging
from typing import Optional
from PyQt5.QtCore import QThread, pyqtSignal, Qt
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton,
    QTreeWidget, QTreeWidgetItem, QComboBox, QLabel, QHeaderView,
    QAbstractItemView, QMessageBox,
)
from ..extractors.base import ExtractedMedia
from ..core.extractor_registry import ExtractorRegistry
from ..shared_constants import QUALITY_LABELS, QUALITY_FORMATS

logger = logging.getLogger(__name__)


class FetchInfoThread(QThread):
    info_ready = pyqtSignal(object, str)
    error_occurred = pyqtSignal(str)

    def __init__(self, url: str):
        super().__init__()
        self.url = url

    def run(self) -> None:
        try:
            extractor = ExtractorRegistry.match(self.url)
            media = extractor.extract(self.url)
            self.info_ready.emit(media, self.url)
        except Exception as e:
            logger.error("Fetch failed for %s: %s", self.url, e)
            self.error_occurred.emit(str(e))


class InputTab(QWidget):
    downloads_requested = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.playlists: dict[str, ExtractedMedia] = {}
        self._fetch_thread: Optional[FetchInfoThread] = None
        self.setup_ui()

    def setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)

        url_layout = QHBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Paste URL here (auto-detected from clipboard)...")
        self.url_input.returnPressed.connect(self.fetch_url)
        self.fetch_btn = QPushButton("Fetch")
        self.fetch_btn.clicked.connect(self.fetch_url)
        url_layout.addWidget(self.url_input)
        url_layout.addWidget(self.fetch_btn)

        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Title", "Quality"])
        self.tree.setColumnWidth(0, 600)
        self.tree.header().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tree.header().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.tree.itemChanged.connect(self._on_item_changed)

        btn_layout = QHBoxLayout()
        self.dl_selected_btn = QPushButton("Download Selected")
        self.dl_selected_btn.clicked.connect(self._request_selected)
        self.dl_all_btn = QPushButton("Download All")
        self.dl_all_btn.clicked.connect(self._request_all)
        self.clear_btn = QPushButton("Clear List")
        self.clear_btn.clicked.connect(self._clear_list)
        btn_layout.addWidget(self.dl_selected_btn)
        btn_layout.addWidget(self.dl_all_btn)
        btn_layout.addStretch()
        btn_layout.addWidget(self.clear_btn)

        main_layout.addLayout(url_layout)
        main_layout.addWidget(self.tree)
        main_layout.addLayout(btn_layout)

    def fetch_url(self) -> None:
        if self._fetch_thread and self._fetch_thread.isRunning():
            return
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "Warning", "Please enter a URL.")
            return
        if not url.startswith(("http://", "https://", "ftp://", "magnet:")):
            url = "https://" + url

        self.fetch_btn.setEnabled(False)
        self.fetch_btn.setText("Fetching...")
        self.url_input.setEnabled(False)
        self._fetch_thread = FetchInfoThread(url)
        self._fetch_thread.info_ready.connect(self._on_info_ready)
        self._fetch_thread.error_occurred.connect(self._on_fetch_error)
        self._fetch_thread.start()

    def _on_info_ready(self, media: ExtractedMedia, url: str) -> None:
        self.fetch_btn.setEnabled(True)
        self.fetch_btn.setText("Fetch")
        self.url_input.setEnabled(True)
        self.url_input.clear()

        self.playlists[url] = media

        if media.is_playlist and media.entries:
            root = QTreeWidgetItem(self.tree)
            root.setText(0, f"📁 {media.title} ({len(media.entries)})")
            root.setCheckState(0, Qt.Checked)
            root.setData(0, Qt.UserRole, url)
            root.setFlags(root.flags() | Qt.ItemIsDragEnabled | Qt.ItemIsDropEnabled)
            for entry in media.entries:
                item = QTreeWidgetItem(root)
                item.setText(0, entry.title)
                item.setCheckState(0, Qt.Checked)
                item.setData(0, Qt.UserRole, entry.url)
                combo = self._make_quality_combo()
                self.tree.setItemWidget(item, 1, combo)
            root.setExpanded(True)
        else:
            root = QTreeWidgetItem(self.tree)
            root.setText(0, f"📁 {media.title}")
            root.setCheckState(0, Qt.Checked)
            root.setData(0, Qt.UserRole, url)
            root.setFlags(root.flags() | Qt.ItemIsDragEnabled | Qt.ItemIsDropEnabled)
            item = QTreeWidgetItem(root)
            item.setText(0, media.title)
            item.setCheckState(0, Qt.Checked)
            item.setData(0, Qt.UserRole, media.url)
            combo = self._make_quality_combo()
            self.tree.setItemWidget(item, 1, combo)
            root.setExpanded(True)

    def _on_fetch_error(self, error_msg: str) -> None:
        self.fetch_btn.setEnabled(True)
        self.fetch_btn.setText("Fetch")
        self.url_input.setEnabled(True)
        QMessageBox.critical(self, "Error", f"Failed to fetch URL:\n{error_msg}")

    def _make_quality_combo(self) -> QComboBox:
        combo = QComboBox()
        for i, label in enumerate(QUALITY_LABELS):
            combo.addItem(label)
            combo.setItemData(i, QUALITY_FORMATS[i])
        return combo

    def _on_item_changed(self, item: QTreeWidgetItem, column: int) -> None:
        if column != 0:
            return
        try:
            self.tree.itemChanged.disconnect(self._on_item_changed)
        except TypeError:
            pass
        if item.childCount() > 0:
            state = item.checkState(0)
            for i in range(item.childCount()):
                item.child(i).setCheckState(0, state)
        else:
            parent = item.parent()
            if parent:
                checked = sum(
                    1 for i in range(parent.childCount())
                    if parent.child(i).checkState(0) == Qt.Checked
                )
                total = parent.childCount()
                if checked == 0:
                    parent.setCheckState(0, Qt.Unchecked)
                elif checked == total:
                    parent.setCheckState(0, Qt.Checked)
                else:
                    parent.setCheckState(0, Qt.PartiallyChecked)
        self.tree.itemChanged.connect(self._on_item_changed)

    def _gather_items(self, checked_only: bool) -> list[dict]:
        items: list[dict] = []
        for i in range(self.tree.topLevelItemCount()):
            root = self.tree.topLevelItem(i)
            url = root.data(0, Qt.UserRole)
            media = self.playlists.get(url)
            if not media:
                continue
            base_dir = media.title
            for j in range(root.childCount()):
                child = root.child(j)
                if checked_only and child.checkState(0) != Qt.Checked:
                    continue
                combo = self.tree.itemWidget(child, 1)
                fmt = combo.currentData() if combo else "best"
                items.append({
                    "title": child.text(0),
                    "url": child.data(0, Qt.UserRole),
                    "fmt": fmt,
                    "playlist_name": base_dir,
                })
        return items

    def _request_selected(self) -> None:
        items = self._gather_items(checked_only=True)
        if not items:
            QMessageBox.information(self, "Info", "No items selected.")
            return
        self.downloads_requested.emit(items)
        self._remove_items_from_tree(items)

    def _request_all(self) -> None:
        items = self._gather_items(checked_only=False)
        if not items:
            QMessageBox.information(self, "Info", "No items to download.")
            return
        self.downloads_requested.emit(items)
        self._remove_items_from_tree(items)

    def _remove_items_from_tree(self, items: list[dict]) -> None:
        processed_urls = {it["url"] for it in items}
        for i in range(self.tree.topLevelItemCount() - 1, -1, -1):
            root = self.tree.topLevelItem(i)
            for j in range(root.childCount() - 1, -1, -1):
                child = root.child(j)
                if child.data(0, Qt.UserRole) in processed_urls:
                    root.removeChild(child)
            if root.childCount() == 0:
                root_url = root.data(0, Qt.UserRole)
                self.playlists.pop(root_url, None)
                self.tree.takeTopLevelItem(i)

    def _clear_list(self) -> None:
        self.tree.clear()
        self.playlists.clear()

    def check_clipboard(self, text: str) -> None:
        if text and ("http://" in text or "https://" in text):
            self.url_input.setText(text)
