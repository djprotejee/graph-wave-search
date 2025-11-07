from __future__ import annotations
from PyQt6.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QPushButton
from ..core.types import SearchResult

class ResultsDialog(QDialog):
    def __init__(self, res: SearchResult, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Результати пошуку")
        lay = QVBoxLayout(self)
        text = QTextEdit(self); text.setReadOnly(True)
        txt = [
            f"Знайдено: {res.found}",
            f"Дистанція (к-ть кроків): {res.distance}",
            f"К-сть розкриттів: {res.expansions}",
            f"Час (мс): {res.elapsed_ms:.3f}",
            f"Шлях (координати): {res.path}",
        ]
        text.setPlainText("\n".join(txt))
        lay.addWidget(text)
        ok = QPushButton("OK", self); ok.clicked.connect(self.accept)
        lay.addWidget(ok)
        self.setLayout(lay)
