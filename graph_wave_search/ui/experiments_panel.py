from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QGroupBox, QVBoxLayout, QHBoxLayout, QLabel,
    QSpinBox, QDoubleSpinBox, QPushButton, QCheckBox, QComboBox,
)

# Matplotlib (вбудований у Qt)
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
import matplotlib.pyplot as plt


# ---------------------------------------------------------------------------
# DTO конфігурації експериментів
# ---------------------------------------------------------------------------
@dataclass
class ExperimentsConfig:
    size_min: int
    size_max: int
    size_step: int
    density: float
    trials: int
    use_bfs: bool
    use_bibfs: bool
    use_ortho4: bool
    use_diag4: bool
    use_full8: bool
    metric: str              # "time_ms" | "expansions" | "distance"
    only_solved_avg: bool    # для time/expansions: усереднювати лише solved
    show_solved_rate: bool   # показувати нижній графік solved_rate
# ---------------------------------------------------------------------------


class ExperimentsPanel(QWidget):
    """
    Панель батч-дослідів:
      – збирання параметрів;
      – запуск/очистка/збереження/завантаження;
      – 2-графікова візуалізація:
          * верхній графік — основна метрика;
          * нижній графік — solved_rate (0..1) з X/Y підписами на “проблемних” N.
    """
    runRequested = pyqtSignal(object)   # ExperimentsConfig
    clearRequested = pyqtSignal()
    saveRequested = pyqtSignal()
    loadRequested = pyqtSignal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)

        # ---- Компактний кореневий лейаут
        root = QVBoxLayout(self)
        root.setContentsMargins(6, 6, 6, 6)
        root.setSpacing(6)

        # ---- Група параметрів
        g = QGroupBox("Досліди (батч)")
        form = QVBoxLayout(g)
        form.setContentsMargins(8, 8, 8, 8)
        form.setSpacing(6)

        # Розміри
        row_size = QHBoxLayout(); row_size.setSpacing(8)
        self.size_min = QSpinBox(); self.size_min.setRange(5, 50); self.size_min.setValue(10)
        self.size_max = QSpinBox(); self.size_max.setRange(5, 50); self.size_max.setValue(30)
        self.size_step = QSpinBox(); self.size_step.setRange(1, 10); self.size_step.setValue(5)
        row_size.addWidget(QLabel("Size from")); row_size.addWidget(self.size_min)
        row_size.addWidget(QLabel("to"));        row_size.addWidget(self.size_max)
        row_size.addWidget(QLabel("step"));      row_size.addWidget(self.size_step)
        form.addLayout(row_size)

        # Генерація
        row_params = QHBoxLayout(); row_params.setSpacing(8)
        self.density = QDoubleSpinBox(); self.density.setRange(0.0, 0.9); self.density.setSingleStep(0.05); self.density.setValue(0.2)
        self.trials  = QSpinBox();        self.trials.setRange(1, 100);   self.trials.setValue(5)
        row_params.addWidget(QLabel("Obstacle density")); row_params.addWidget(self.density)
        row_params.addWidget(QLabel("Trials per size"));   row_params.addWidget(self.trials)
        form.addLayout(row_params)

        # Алгоритми
        row_flags1 = QHBoxLayout(); row_flags1.setSpacing(8)
        self.chk_bfs = QCheckBox("BFS");   self.chk_bfs.setChecked(True)
        self.chk_bibfs = QCheckBox("BiBFS"); self.chk_bibfs.setChecked(True)
        row_flags1.addWidget(self.chk_bfs); row_flags1.addWidget(self.chk_bibfs)
        form.addLayout(row_flags1)

        # Політики
        row_flags2 = QHBoxLayout(); row_flags2.setSpacing(8)
        self.chk_ortho4 = QCheckBox("ORTHO_4"); self.chk_ortho4.setChecked(True)
        self.chk_diag4  = QCheckBox("DIAG_4");  self.chk_diag4.setChecked(False)
        self.chk_full8  = QCheckBox("FULL_8");  self.chk_full8.setChecked(True)
        row_flags2.addWidget(self.chk_ortho4); row_flags2.addWidget(self.chk_diag4); row_flags2.addWidget(self.chk_full8)
        form.addLayout(row_flags2)

        # Метрика + опції
        row_metric = QHBoxLayout(); row_metric.setSpacing(8)
        self.metric = QComboBox(); self.metric.addItems(["time_ms", "expansions", "distance"])
        self.only_solved_avg = QCheckBox("Only solvable in avg"); self.only_solved_avg.setChecked(True)
        self.show_solved_rate = QCheckBox("Show solved rate");    self.show_solved_rate.setChecked(True)
        row_metric.addWidget(QLabel("Metric")); row_metric.addWidget(self.metric)
        row_metric.addWidget(self.only_solved_avg); row_metric.addWidget(self.show_solved_rate)
        form.addLayout(row_metric)

        # Кнопки
        row_btn = QHBoxLayout(); row_btn.setSpacing(8)
        self.btn_run  = QPushButton("Run experiments")
        self.btn_clear = QPushButton("Clear")
        self.btn_save = QPushButton("Save CSV")
        self.btn_load = QPushButton("Load CSV")
        self.lbl_status = QLabel("—")
        row_btn.addWidget(self.btn_run)
        row_btn.addWidget(self.btn_clear)
        row_btn.addWidget(self.btn_save)
        row_btn.addWidget(self.btn_load)
        row_btn.addWidget(self.lbl_status, 1, Qt.AlignmentFlag.AlignRight)
        form.addLayout(row_btn)

        g.setLayout(form)
        root.addWidget(g)

        # ---- Фігура з двома осями: верхня (метрика), нижня (solved_rate)
        # Співвідношення висот: 3:1, невеликий hspace
        self.fig = plt.figure(figsize=(7.2, 5.2))
        gs = self.fig.add_gridspec(nrows=2, ncols=1, height_ratios=[3, 1], hspace=0.18)
        self.ax_metric = self.fig.add_subplot(gs[0, 0])
        self.ax_rate   = self.fig.add_subplot(gs[1, 0], sharex=self.ax_metric)

        # Поля фігури — залишаємо повітря під “шапку”-легенду зверху
        self.fig.subplots_adjust(left=0.08, right=0.88, top=0.84, bottom=0.12)

        self.canvas = FigureCanvas(self.fig)
        root.addWidget(self.canvas)

        self._top_legend = None   # посилання на “шапку”-легенду (fig-level)

        # Сигнали
        self.btn_run.clicked.connect(self._emit_run)
        self.btn_clear.clicked.connect(self._emit_clear)
        self.btn_save.clicked.connect(self._emit_save)
        self.btn_load.clicked.connect(self._emit_load)

    # -----------------------------------------------------------------------
    # Публічний API
    # -----------------------------------------------------------------------
    def current_config(self) -> ExperimentsConfig:
        """Зібрати параметри з UI у DTO."""
        return ExperimentsConfig(
            size_min=self.size_min.value(),
            size_max=self.size_max.value(),
            size_step=self.size_step.value(),
            density=self.density.value(),
            trials=self.trials.value(),
            use_bfs=self.chk_bfs.isChecked(),
            use_bibfs=self.chk_bibfs.isChecked(),
            use_ortho4=self.chk_ortho4.isChecked(),
            use_diag4=self.chk_diag4.isChecked(),
            use_full8=self.chk_full8.isChecked(),
            metric=self.metric.currentText(),
            only_solved_avg=self.only_solved_avg.isChecked(),
            show_solved_rate=self.show_solved_rate.isChecked(),
        )

    def show_results(self, series: List[Dict], ylabel: str) -> None:
        """
        Намалювати результати.
        Очікуваний формат кожного елемента series:
          {
            "label":  str,              # підпис серії
            "xs":     List[int],        # розміри N
            "ys":     List[float],      # середні значення метрики
            "solved": List[int],        # скільки solved для кожного N
            "total":  List[int],        # скільки прогонів для кожного N
          }
        """
        # Очистити осі
        self.ax_metric.clear()
        self.ax_rate.clear()

        # Прибрати попередню фігурну легенду, якщо була
        if self._top_legend is not None:
            try:
                self._top_legend.remove()
            except Exception:
                pass
            self._top_legend = None

        # --- Побудова верхнього графіка (метрика)
        metric_lines: List[tuple] = []
        for s in series:
            xs = s.get("xs", [])
            ys = s.get("ys", [])
            if xs and ys:
                (ln,) = self.ax_metric.plot(xs, ys, marker="o", linewidth=1.6)
                metric_lines.append((ln, s))

        self.ax_metric.set_xlabel("Grid size (N x N)")
        self.ax_metric.set_ylabel(ylabel)
        self.ax_metric.grid(True, alpha=0.3)

        # --- Побудова нижнього графіка (solved_rate), якщо увімкнено
        if self.show_solved_rate.isChecked() and metric_lines:
            for ln, s in metric_lines:
                xs = s.get("xs", [])
                solved = s.get("solved", [])
                total = s.get("total", [])
                if not (xs and solved and total) or len(xs) != len(solved) or len(xs) != len(total):
                    continue

                # Обчислити rate та намалювати тією ж палітрою
                rates = [(solved[i] / total[i]) if total[i] else 0.0 for i in range(len(xs))]
                self.ax_rate.plot(xs, rates, linestyle="--", marker="x",
                                  alpha=0.95, color=ln.get_color(), linewidth=1.3)

                # Маркери X/Y на верхньому графіку для точок із rate<1
                ys = s.get("ys", [])
                x_bad, y_bad, lab_bad = [], [], []
                for i, r in enumerate(rates):
                    if r < 1.0 and i < len(ys):
                        x_bad.append(xs[i]); y_bad.append(ys[i]); lab_bad.append(f"{solved[i]}/{total[i]}")
                if x_bad:
                    self.ax_metric.scatter(x_bad, y_bad, marker="o", facecolors="none",
                                           edgecolors=ln.get_color(), linewidths=1.2)
                    for xi, yi, txt in zip(x_bad, y_bad, lab_bad):
                        self.ax_metric.annotate(
                            txt, (xi, yi), xytext=(4, 4),
                            textcoords="offset points", fontsize=8,
                            ha="left", va="bottom", color=ln.get_color()
                        )

            self.ax_rate.set_ylim(0.0, 1.05)
            self.ax_rate.set_ylabel("Solved rate")
            self.ax_rate.set_xlabel("Grid size (N x N)")
            self.ax_rate.grid(True, alpha=0.25)
            self.ax_rate.set_yticks([0.0, 0.25, 0.5, 0.75, 1.0])
            self.ax_rate.set_visible(True)
        else:
            # Якщо вимкнено — ховаємо нижню вісь
            self.ax_rate.set_visible(False)

        # --- Узгодити масштаби X і задати невеликі бокові буфери
        self.ax_metric.relim()
        self.ax_metric.autoscale(enable=True, axis="x", tight=True)
        self.ax_metric.margins(x=0.10)  # ← 5% запасу зліва/справа
        self.ax_metric.label_outer()  # підписи X лише внизу

        if self.show_solved_rate.isChecked() and metric_lines:
            # завдяки sharex нижня вісь матиме ті ж межі; просто задаємо буфери
            self.ax_rate.margins(x=0.10)

        # --- Фігурна “шапка”-легенда (по лініях метрики, зверху, без перекриття)
        self._top_legend = self._draw_top_legend(metric_lines)

        # Компактна розкладка із запасом під шапку
        self.fig.tight_layout(rect=[0.06, 0.07, 0.88, 0.84])
        self.canvas.draw_idle()
        self.lbl_status.setText("Done")

    # -----------------------------------------------------------------------
    # Внутрішні утиліти
    # -----------------------------------------------------------------------
    def _draw_top_legend(self, metric_lines: List[tuple]):
        """
        Малює компактний блок підписів згори (над полем побудови),
        щоб підписи не перекривали графіки і не злипалися.
        Повертає об'єкт легенди (щоб можна було видалити при Clear).
        """
        if not metric_lines:
            return None

        handles = [ln for (ln, _) in metric_lines]
        labels  = [s.get("label", "") for (_, s) in metric_lines]

        # До 3 колонок у ряд — решта переноситься нижче.
        ncol = max(1, min(3, len(handles)))

        leg = self.fig.legend(
            handles,
            labels,
            loc="upper center",
            bbox_to_anchor=(0.5, 0.985),
            ncol=ncol,
            frameon=False,
            borderaxespad=0.0,
            handlelength=2.6,
            columnspacing=1.4,
            fontsize=9,
        )
        # Трохи товстіші зразки ліній у легенді
        for h in leg.legend_handles:
            try:
                h.set_linewidth(2.0)
            except Exception:
                pass
        return leg

    # -----------------------------------------------------------------------
    # Емісії сигналів
    # -----------------------------------------------------------------------
    def _emit_run(self) -> None:
        self.lbl_status.setText("Running…")
        self.runRequested.emit(self.current_config())

    def _emit_clear(self) -> None:
        # Повне очищення: обидві осі + шапка-легенда, рестарт полів
        self.ax_metric.clear()
        self.ax_rate.clear()
        self.ax_rate.set_visible(True)  # відновимо видимість на випадок, якщо була вимкнена

        if self._top_legend is not None:
            try:
                self._top_legend.remove()
            except Exception:
                pass
            self._top_legend = None

        # Поля фігури назад під шапку
        self.fig.subplots_adjust(left=0.08, right=0.88, top=0.84, bottom=0.12)

        self.canvas.draw_idle()
        self.lbl_status.setText("Cleared")
        self.clearRequested.emit()

    def _emit_save(self) -> None:
        self.saveRequested.emit()

    def _emit_load(self) -> None:
        self.loadRequested.emit()
