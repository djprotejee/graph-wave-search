from __future__ import annotations
from typing import List, Tuple
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QTextEdit, QHBoxLayout, QGroupBox

from ..core.types import SearchResult

# matplotlib embed
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
import matplotlib.pyplot as plt

class ResultsPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._res: SearchResult | None = None

        root = QVBoxLayout(self)

        g_summary = QGroupBox("Підсумки")
        lsum = QVBoxLayout(g_summary)
        self.lbl_summary = QLabel("Знайдено: — | Дистанція: — | Розкриттів: — | Час: — мс", self)
        self.lbl_steps = QLabel("Крок анімації: 0 / 0", self)
        lsum.addWidget(self.lbl_summary)
        lsum.addWidget(self.lbl_steps)
        root.addWidget(g_summary)

        g_plot = QGroupBox("Графік розміру фронту за кроками")
        lplot = QVBoxLayout(g_plot)
        self.fig, self.ax = plt.subplots()
        self.canvas = FigureCanvas(self.fig)
        lplot.addWidget(self.canvas)
        root.addWidget(g_plot)

        g_path = QGroupBox("Шлях (координати)")
        lpath = QVBoxLayout(g_path)
        self.txt_path = QTextEdit(self); self.txt_path.setReadOnly(True)
        lpath.addWidget(self.txt_path)
        root.addWidget(g_path)

        self.setLayout(root)
        self._sizes_s: List[int] = []
        self._sizes_t: List[int] = []

    def _compute_sizes(self):
        self._sizes_s, self._sizes_t = [], []
        if not self._res:
            return
        if self._res.frontier_by_step:
            self._sizes_s = [len(step) for step in self._res.frontier_by_step]
        elif self._res.frontier_bi_steps:
            for s,t in self._res.frontier_bi_steps:
                self._sizes_s.append(len(s))
                self._sizes_t.append(len(t))

    def _redraw_plot(self, step: int = 0):
        self.ax.clear()
        drew_any = False
        if self._sizes_s:
            self.ax.plot(range(len(self._sizes_s)), self._sizes_s, marker="o", label="S")
            drew_any = True
        if self._sizes_t:
            self.ax.plot(range(len(self._sizes_t)), self._sizes_t, marker="o", label="T")
            drew_any = True
        # вертикальна лінія поточного кроку
        if self._res:
            total = max(len(self._sizes_s), len(self._sizes_t))
            if total > 0:
                self.ax.axvline(min(step, max(0, total - 1)), linestyle="--")
        self.ax.set_xlabel("Крок")
        self.ax.set_ylabel("Розмір фронту")
        self.fig.subplots_adjust(bottom=0.18)
        if drew_any:
            self.ax.legend(loc="best")
        self.ax.grid(True, alpha=0.3)
        self.canvas.draw_idle()

    def set_result(self, res: SearchResult | None) -> None:
        self._res = res
        if not res:
            self.lbl_summary.setText("Знайдено: — | Дистанція: — | Розкриттів: — | Час: — мс")
            self.lbl_steps.setText("Крок анімації: 0 / 0")
            self.txt_path.clear()
            self._sizes_s = self._sizes_t = []
            self._redraw_plot(0)
            return
        vertices = len(res.path) if (res.path and res.found) else 0
        self.lbl_summary.setText(
            f"Знайдено: {res.found} | Дистанція (кроки): {res.distance} | "
            f"Вершин у шляху: {vertices} | "
            f"Розкриттів: {res.expansions} | Час: {res.elapsed_ms:.3f} мс"
        )
        total = len(res.frontier_by_step) if res.frontier_by_step else len(res.frontier_bi_steps or [])
        self.lbl_steps.setText(f"Крок анімації: 0 / {total}")
        self.txt_path.setPlainText(str(res.path))
        self._compute_sizes()
        self._redraw_plot(0)

    def update_step(self, step: int) -> None:
        if not self._res:
            self.lbl_steps.setText("Крок анімації: 0 / 0")
            return
        total = len(self._res.frontier_by_step) if self._res.frontier_by_step else len(self._res.frontier_bi_steps or [])
        self.lbl_steps.setText(f"Крок анімації: {min(step, total)} / {total}")
        self._redraw_plot(step)
