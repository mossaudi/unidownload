import json
import logging
import os
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QTreeWidget, QTreeWidgetItem, QComboBox, QProgressBar
from ..shared_constants import QUALITY_LABELS, QUALITY_FORMATS
from ..ui.downloads_tab import COL_SPEED, COL_ETA, COL_STATUS, COL_PATH, COL_FMT

logger = logging.getLogger(__name__)

STATE_FILE = "app_state.json"


class AppStateManager:
    def __init__(self, state_path: str = STATE_FILE):
        self.state_path = state_path

    def save(self, input_tree: QTreeWidget, download_tree: QTreeWidget) -> None:
        state = {
            "input_tree": self._serialize_input_tree(input_tree),
            "download_tree": self._serialize_download_tree(download_tree),
        }
        try:
            with open(self.state_path, "w", encoding="utf-8") as f:
                json.dump(state, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.warning("Failed to save state: %s", e)

    def load(self, input_tree: QTreeWidget, download_tree: QTreeWidget) -> bool:
        if not os.path.exists(self.state_path):
            return False
        try:
            with open(self.state_path, "r", encoding="utf-8") as f:
                state = json.load(f)
        except Exception as e:
            logger.warning("Failed to load state file: %s", e)
            return False

        try:
            self._deserialize_input_tree(state.get("input_tree", []), input_tree)
            self._deserialize_download_tree(state.get("download_tree", []), download_tree)
            return True
        except Exception as e:
            logger.error("Failed to restore state: %s", e)
            return False

    def _serialize_input_tree(self, tree: QTreeWidget) -> list[dict]:
        result = []
        for i in range(tree.topLevelItemCount()):
            root = tree.topLevelItem(i)
            children = []
            for j in range(root.childCount()):
                child = root.child(j)
                combo = tree.itemWidget(child, 1)
                children.append({
                    "title": child.text(0),
                    "url": child.data(0, Qt.UserRole),
                    "checked": child.checkState(0) == Qt.Checked,
                    "fmt_idx": combo.currentIndex() if combo else 0,
                })
            result.append({
                "title": root.text(0),
                "url": root.data(0, Qt.UserRole),
                "checked": root.checkState(0) == Qt.Checked,
                "children": children,
            })
        return result

    def _serialize_download_tree(self, tree: QTreeWidget) -> list[dict]:
        result = []
        for i in range(tree.topLevelItemCount()):
            parent = tree.topLevelItem(i)
            children = []
            for j in range(parent.childCount()):
                child = parent.child(j)
                status = child.text(COL_STATUS)
                if status in ("Downloading", "Initializing"):
                    status = "Stopped"
                p_bar = tree.itemWidget(child, 1)
                children.append({
                    "title": child.text(0),
                    "status": status,
                    "url": child.data(0, Qt.UserRole),
                    "path": child.text(COL_PATH),
                    "fmt": child.text(COL_FMT),
                    "progress": p_bar.value() if p_bar else 0,
                })
            result.append({
                "title": parent.text(0),
                "children": children,
            })
        return result

    def _deserialize_input_tree(self, data: list[dict], tree: QTreeWidget) -> None:
        tree.clear()
        for root_d in data:
            root = QTreeWidgetItem(tree)
            root.setText(0, root_d.get("title", ""))
            root.setData(0, Qt.UserRole, root_d.get("url", ""))
            root.setCheckState(0, Qt.Checked if root_d.get("checked") else Qt.Unchecked)
            root.setFlags(root.flags() | Qt.ItemIsDragEnabled | Qt.ItemIsDropEnabled)
            for child_d in root_d.get("children", []):
                child_url = child_d.get("url")
                if not child_url:
                    logger.warning("Skipping state entry with missing URL: %s", child_d.get("title", "unknown"))
                    continue
                child = QTreeWidgetItem(root)
                child.setText(0, child_d.get("title", ""))
                child.setData(0, Qt.UserRole, child_url)
                child.setCheckState(0, Qt.Checked if child_d.get("checked") else Qt.Unchecked)
                combo = QComboBox()
                combo.addItems(QUALITY_LABELS)
                for idx, fmt_str in enumerate(QUALITY_FORMATS):
                    combo.setItemData(idx, fmt_str)
                combo.setCurrentIndex(child_d.get("fmt_idx", 0))
                tree.setItemWidget(child, 1, combo)
            root.setExpanded(True)

    def _deserialize_download_tree(self, data: list[dict], tree: QTreeWidget) -> None:
        tree.clear()
        for parent_d in data:
            parent = QTreeWidgetItem(tree)
            parent.setText(0, parent_d.get("title", ""))
            parent.setFlags(
                parent.flags()
                | Qt.ItemIsEditable
                | Qt.ItemIsDragEnabled
                | Qt.ItemIsDropEnabled
            )
            for child_d in parent_d.get("children", []):
                child = QTreeWidgetItem(parent)
                child.setText(0, child_d.get("title", ""))
                child.setText(COL_SPEED, "-")
                child.setText(COL_ETA, "-")
                child.setText(COL_STATUS, child_d.get("status", "Stopped"))
                child.setData(0, Qt.UserRole, child_d.get("url", ""))
                child.setText(COL_PATH, child_d.get("path", ""))
                child.setText(COL_FMT, child_d.get("fmt", "bestvideo+bestaudio/best"))
                child.setFlags(child.flags() | Qt.ItemIsEditable)
                p_bar = QProgressBar()
                p_bar.setValue(child_d.get("progress", 0))
                tree.setItemWidget(child, 1, p_bar)
            parent.setExpanded(True)
