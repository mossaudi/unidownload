import logging
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QTextEdit, QPushButton, QHBoxLayout


class QTextEditLogger(logging.Handler):
    def __init__(self, text_edit: QTextEdit):
        super().__init__()
        self.text_edit = text_edit

    def emit(self, record: logging.LogRecord) -> None:
        msg = self.format(record)
        safe = msg.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        self.text_edit.append(safe)


class LogTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()

    def setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.clear_btn = QPushButton("Clear Log")
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_layout.addWidget(self.clear_btn)
        layout.addWidget(self.log_text)
        layout.addLayout(btn_layout)

        self.log_handler = QTextEditLogger(self.log_text)
        self.log_handler.setFormatter(
            logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
        )

        self.clear_btn.clicked.connect(self.log_text.clear)

    def attach_logger(self, logger: logging.Logger) -> None:
        logger.addHandler(self.log_handler)
