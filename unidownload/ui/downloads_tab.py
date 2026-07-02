import logging
import os
import pyperclip
from typing import Optional
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QTreeWidget, QTreeWidgetItem, QHeaderView, QProgressBar,
    QAbstractItemView, QMenu, QAction, QMessageBox,
)
from ..core.download_queue import DownloadManager

logger = logging.getLogger(__name__)

COL_TITLE = 0
COL_PROGRESS = 1
COL_SPEED = 2
COL_ETA = 3
COL_STATUS = 4
COL_URL = 5
COL_PATH = 6
COL_FMT = 7


class DownloadsTab(QWidget):
    def __init__(self, manager: DownloadManager, parent=None):
        super().__init__(parent)
        self.manager = manager
        self.url_item_map: dict[str, QTreeWidgetItem] = {}
        self.manager.state_changed.connect(self._on_state_changed)
        self.setup_ui()

    def setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        controls = QHBoxLayout()
        self.stats_label = QLabel("Active: 0 | Pending: 0 | Status: Paused")
        self.btn_start = QPushButton("Start Queue")
        self.btn_start.setObjectName("startBtn")
        self.btn_start.clicked.connect(self._on_start_clicked)
        self.btn_stop = QPushButton("Stop")
        self.btn_stop.setObjectName("stopBtn")
        self.btn_stop.clicked.connect(self._on_stop_clicked)
        stop_menu = QMenu(self)
        action_force = QAction("Force Stop Immediately", self)
        action_force.triggered.connect(self.manager.stop_all_immediate)
        action_graceful = QAction("Finish Active & Stop", self)
        action_graceful.triggered.connect(self.manager.stop_gracefully)
        stop_menu.addAction(action_force)
        stop_menu.addAction(action_graceful)
        self.btn_stop.setMenu(stop_menu)
        self.btn_stop.setEnabled(False)
        self.btn_clear = QPushButton("Clear Finished")
        self.btn_clear.clicked.connect(self.clear_finished)
        controls.addWidget(self.stats_label)
        controls.addStretch()
        controls.addWidget(self.btn_start)
        controls.addWidget(self.btn_stop)
        controls.addWidget(self.btn_clear)

        self.tree = QTreeWidget()
        self.tree.setColumnCount(8)
        self.tree.setHeaderLabels(
            ["Title", "Progress", "Speed", "ETA", "Status", "URL", "Path", "Fmt"]
        )
        self.tree.setColumnWidth(COL_TITLE, 400)
        self.tree.setColumnWidth(COL_PROGRESS, 150)
        self.tree.setColumnHidden(COL_URL, True)
        self.tree.setColumnHidden(COL_PATH, True)
        self.tree.setColumnHidden(COL_FMT, True)
        self.tree.setDragEnabled(True)
        self.tree.setAcceptDrops(True)
        self.tree.setDragDropMode(QAbstractItemView.InternalMove)
        self.tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._show_context_menu)
        self.tree.setEditTriggers(
            QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed
        )
        self.tree.itemChanged.connect(self._on_item_renamed)

        layout.addWidget(self.tree)
        layout.addLayout(controls)

    def add_item(self, title: str, url: str, path: str, fmt: str, playlist_name: str = "") -> QTreeWidgetItem:
        if url in self.url_item_map:
            return self.url_item_map[url]

        if playlist_name:
            parent: Optional[QTreeWidgetItem] = None
            for i in range(self.tree.topLevelItemCount()):
                node = self.tree.topLevelItem(i)
                if node.text(0) == playlist_name:
                    parent = node
                    break
            if not parent:
                parent = QTreeWidgetItem(self.tree)
                parent.setText(0, playlist_name)
                parent.setExpanded(True)
                parent.setFlags(
                    parent.flags()
                    | Qt.ItemIsEditable
                    | Qt.ItemIsDragEnabled
                    | Qt.ItemIsDropEnabled
                )
            child = QTreeWidgetItem(parent)
            child.setText(COL_TITLE, title)
            child.setText(COL_SPEED, "-")
            child.setText(COL_ETA, "-")
            child.setText(COL_STATUS, "Queued")
            child.setData(0, Qt.UserRole, url)
            child.setText(COL_PATH, path)
            child.setText(COL_FMT, fmt)
            child.setFlags(child.flags() | Qt.ItemIsEditable)
            p_bar = QProgressBar()
            p_bar.setValue(0)
            self.tree.setItemWidget(child, COL_PROGRESS, p_bar)
            self.url_item_map[url] = child
            return child

        child = QTreeWidgetItem(self.tree)
        child.setText(COL_TITLE, title)
        child.setText(COL_SPEED, "-")
        child.setText(COL_ETA, "-")
        child.setText(COL_STATUS, "Queued")
        child.setData(0, Qt.UserRole, url)
        child.setText(COL_PATH, path)
        child.setText(COL_FMT, fmt)
        child.setFlags(child.flags() | Qt.ItemIsEditable)
        p_bar = QProgressBar()
        p_bar.setValue(0)
        self.tree.setItemWidget(child, COL_PROGRESS, p_bar)
        self.url_item_map[url] = child
        return child

    def update_progress(self, url: str, percent: int, speed: str, eta: str, status: str) -> None:
        item = self.url_item_map.get(url)
        if not item:
            return
        p_bar = self.tree.itemWidget(item, COL_PROGRESS)
        if p_bar:
            p_bar.setValue(percent)
        item.setText(COL_SPEED, speed)
        item.setText(COL_ETA, eta)
        item.setText(COL_STATUS, status)

    def mark_finished(self, url: str, success: bool, message: str) -> None:
        item = self.url_item_map.get(url)
        if not item:
            return
        item.setText(COL_STATUS, message)
        if success:
            p_bar = self.tree.itemWidget(item, COL_PROGRESS)
            if p_bar:
                p_bar.setValue(100)
            item.setText(COL_SPEED, "-")
            item.setText(COL_ETA, "-")

    def mark_error(self, url: str, message: str) -> None:
        item = self.url_item_map.get(url)
        if not item:
            return
        item.setText(COL_STATUS, "Error")
        item.setToolTip(COL_STATUS, message)

    def clear_finished(self) -> None:
        for i in range(self.tree.topLevelItemCount() - 1, -1, -1):
            item = self.tree.topLevelItem(i)
            if item.childCount() > 0:
                for j in range(item.childCount() - 1, -1, -1):
                    child = item.child(j)
                    status = child.text(COL_STATUS)
                    if status in ("Completed", "Error", "Stopped"):
                        url = child.data(0, Qt.UserRole)
                        self.url_item_map.pop(url, None)
                        item.removeChild(child)
                if item.childCount() == 0:
                    self.tree.takeTopLevelItem(i)
            else:
                status = item.text(COL_STATUS)
                if status in ("Completed", "Error", "Stopped"):
                    url = item.data(0, Qt.UserRole)
                    self.url_item_map.pop(url, None)
                    self.tree.takeTopLevelItem(i)
        self._on_state_changed()

    def _on_state_changed(self) -> None:
        active = self.manager.active_count
        queued = self.manager.queued_count
        status_text = self.manager.get_status_summary()
        self.stats_label.setText(status_text)
        self.btn_start.setEnabled(
            not self.manager.queue_running or self.manager.stop_after_current
        )
        if self.manager.stop_after_current:
            self.btn_start.setText("Cancel Stop & Resume")
        else:
            self.btn_start.setText("Start Queue")
        self.btn_stop.setEnabled(self.manager.queue_running or active > 0)

    def _on_start_clicked(self) -> None:
        self.manager.resume()
        self._re_enqueue_stale_items()

    def _on_stop_clicked(self) -> None:
        self.manager.stop_all_immediate()

    def _re_enqueue_stale_items(self) -> None:
        for i in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(i)
            if item.childCount() > 0:
                for j in range(item.childCount()):
                    child = item.child(j)
                    if child.text(COL_STATUS) in ("Stopped", "Error"):
                        self._re_enqueue_item(child)
            else:
                if item.text(COL_STATUS) in ("Stopped", "Error"):
                    self._re_enqueue_item(item)

    def _re_enqueue_item(self, item: QTreeWidgetItem) -> None:
        url = item.data(0, Qt.UserRole)
        if not url:
            return
        title = item.text(COL_TITLE)
        path = item.text(COL_PATH)
        fmt = item.text(COL_FMT)
        worker = self.manager.re_enqueue(url, fmt, path, title)
        if worker:
            worker.progress.connect(self.update_progress)
            worker.finished.connect(self.mark_finished)
            worker.error.connect(self.mark_error)
            item.setText(COL_STATUS, "Queued")
            item.setText(COL_SPEED, "-")
            item.setText(COL_ETA, "-")
            p_bar = self.tree.itemWidget(item, COL_PROGRESS)
            if p_bar:
                p_bar.setValue(0)

    def _show_context_menu(self, position) -> None:
        item = self.tree.itemAt(position)
        if not item or item.childCount() > 0:
            return
        menu = QMenu()
        url = item.data(0, Qt.UserRole)
        if url:
            action_resume = QAction("Resume/Retry", self)
            action_resume.triggered.connect(
                lambda: self._re_enqueue_item(item)
            )
            action_stop = QAction("Stop", self)
            action_stop.triggered.connect(lambda: self.manager.stop_worker(url))
            action_copy = QAction("Copy URL", self)
            action_copy.triggered.connect(lambda: pyperclip.copy(url))
            path = item.text(COL_PATH)
            action_open = QAction("Open Folder", self)
            action_open.triggered.connect(lambda: self._open_folder(path))
            menu.addAction(action_resume)
            menu.addAction(action_stop)
            menu.addSeparator()
            menu.addAction(action_open)
            menu.addAction(action_copy)
        action_del = QAction("Remove", self)
        action_del.triggered.connect(lambda: self._remove_item(item))
        menu.addSeparator()
        menu.addAction(action_del)
        menu.exec_(self.tree.viewport().mapToGlobal(position))

    def _remove_item(self, item: QTreeWidgetItem) -> None:
        url = item.data(0, Qt.UserRole)
        if url:
            self.manager.stop_worker(url)
            self.url_item_map.pop(url, None)
        parent = item.parent()
        if parent:
            parent.removeChild(item)
            if parent.childCount() == 0:
                parent_url = parent.data(0, Qt.UserRole)
                if not parent_url:
                    self.tree.takeTopLevelItem(self.tree.indexOfTopLevelItem(parent))
        else:
            self.tree.takeTopLevelItem(self.tree.indexOfTopLevelItem(item))

    def _on_item_renamed(self, item: QTreeWidgetItem, column: int) -> None:
        if column == COL_TITLE:
            url = item.data(0, Qt.UserRole)
            worker = self.manager.active_workers.get(url)
            if worker:
                worker.set_title(item.text(0))

    def _open_folder(self, path: str) -> None:
        try:
            if os.path.isfile(path):
                path = os.path.dirname(path)
            os.startfile(path)
        except Exception as e:
            logger.warning("Failed to open folder %s: %s", path, e)
