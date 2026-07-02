DARK_STYLESHEET = """
QMainWindow, QWidget { background-color: #1e1e1e; color: #f0f0f0; font-family: 'Segoe UI', sans-serif; font-size: 14px; }
QTabWidget::pane { border: 1px solid #3d3d3d; background-color: #1e1e1e; }
QTabBar::tab { background: #2d2d2d; color: #bbb; padding: 8px 20px; }
QTabBar::tab:selected { background: #3d3d3d; color: #fff; border-bottom: 2px solid #007acc; }
QLineEdit { background-color: #2d2d2d; border: 1px solid #3d3d3d; padding: 8px; border-radius: 4px; color: #fff; }
QPushButton { background-color: #007acc; color: white; padding: 8px 16px; border-radius: 4px; font-weight: bold; }
QPushButton:hover { background-color: #0062a3; }
QPushButton:disabled { background-color: #3d3d3d; color: #777; }
QPushButton#stopBtn { background-color: #d32f2f; padding-right: 20px; }
QPushButton#stopBtn::menu-indicator { subcontrol-origin: padding; subcontrol-position: center right; right: 8px; }
QPushButton#stopBtn:disabled { background-color: #5a1e1e; }
QPushButton#startBtn { background-color: #2e7d32; }
QPushButton#startBtn:disabled { background-color: #1b471e; }
QTreeWidget { background-color: #252526; border: 1px solid #3d3d3d; }
QHeaderView::section { background-color: #333333; padding: 5px; border: none; color: #ddd; }
QProgressBar { border: 1px solid #3d3d3d; border-radius: 4px; text-align: center; background-color: #2d2d2d; }
QProgressBar::chunk { background-color: #007acc; }
QMenu { background-color: #2d2d2d; border: 1px solid #3d3d3d; color: #fff; }
QMenu::item { padding: 8px 20px; }
QMenu::item:selected { background-color: #007acc; }
QTextEdit { background-color: #252526; border: 1px solid #3d3d3d; color: #e0e0e0; }
"""
