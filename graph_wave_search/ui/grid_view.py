from __future__ import annotations
from typing import Optional, Tuple, List

from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import QPainter, QColor, QPen
from PyQt6.QtCore import Qt, QRect, QSize

from ..core.grid import Grid
from ..core.types import SearchResult, Coord

CELL = 24
MARGIN = 10


class GridView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.grid: Optional[Grid] = None
        self.start: Coord = (0, 0)
        self.goal: Coord = (0, 0)
        self.anim_step: int = 0
        self.result: Optional[SearchResult] = None
        self.allow_edit: bool = True
        self.show_numbers: bool = True
        self.heatmap_mode: bool = True
        self.setMinimumSize(600, 600)

    # ---------- публічні API ----------
    def set_grid(self, grid: Grid) -> None:
        self.grid = grid
        self.start = (0, 0)
        self.goal = (grid.rows - 1, grid.cols - 1)
        self.anim_step = 0
        self.result = None
        self.update()

    def set_result(self, res: Optional[SearchResult]) -> None:
        self.result = res
        self.anim_step = 0
        self.update()

    def set_show_numbers(self, on: bool) -> None:
        self.show_numbers = on
        self.update()

    def set_heatmap_mode(self, on: bool) -> None:
        self.heatmap_mode = on
        self.update()

    def reset_animation(self) -> None:
        self.anim_step = 0
        self.update()

    def step_once(self) -> bool:
        """
        Зробити один крок анімації. Повертає True, якщо анімацію завершено.
        """
        if not self.result:
            return True
        if self.anim_step < self._total_steps():
            self.anim_step += 1
            self.update()
        return self.anim_step >= self._total_steps()

    def is_finished(self) -> bool:
        return (self.result is None) or (self.anim_step >= self._total_steps())

    # ---------- Qt ----------
    def sizeHint(self) -> QSize:
        if not self.grid:
            return super().sizeHint()
        w = self.grid.cols * CELL + 2 * MARGIN
        h = self.grid.rows * CELL + 2 * MARGIN
        return QSize(w, h)

    def paintEvent(self, e):
        p = QPainter(self)
        # фон вікна
        p.fillRect(self.rect(), QColor(30, 30, 30))

        if not self.grid:
            return

        m = self.grid.to_matrix()

        # 1) базове малювання клітин (стіна/вільно)
        for r in range(self.grid.rows):
            for c in range(self.grid.cols):
                x = MARGIN + c * CELL
                y = MARGIN + r * CELL
                rect = QRect(x, y, CELL, CELL)
                if m[r, c] == -1:
                    p.fillRect(rect, QColor(55, 55, 55))  # стіна
                else:
                    p.fillRect(rect, QColor(240, 240, 240))  # вільно

        # 2) відвідані та фронти (включно з двокольоровими для BiBFS)
        if self.result:
            # відвідані сумарно
            vis = self.result.visited_mask
            if vis is not None:
                for r in range(self.grid.rows):
                    for c in range(self.grid.cols):
                        if vis[r, c]:
                            x = MARGIN + c * CELL
                            y = MARGIN + r * CELL
                            p.fillRect(QRect(x, y, CELL, CELL), QColor(200, 220, 255))

            # анімація фронтів
            if self.result.frontier_bi_steps is not None:
                # ДВОнапрямний: S = блакитний, T = помаранчевий
                upto = min(self.anim_step, len(self.result.frontier_bi_steps))
                for i in range(upto):
                    s_list, t_list = self.result.frontier_bi_steps[i]
                    for (r, c) in s_list:
                        x = MARGIN + c * CELL
                        y = MARGIN + r * CELL
                        p.fillRect(QRect(x, y, CELL, CELL), QColor(120, 180, 255))
                    for (r, c) in t_list:
                        x = MARGIN + c * CELL
                        y = MARGIN + r * CELL
                        p.fillRect(QRect(x, y, CELL, CELL), QColor(255, 180, 120))
            else:
                # Звичайний BFS (один фронт)
                if self.result.frontier_by_step:
                    upto = min(self.anim_step, len(self.result.frontier_by_step))
                    for i in range(upto):
                        for (r, c) in self.result.frontier_by_step[i]:
                            x = MARGIN + c * CELL
                            y = MARGIN + r * CELL
                            # легке чергування відтінків для шарів
                            p.fillRect(QRect(x, y, CELL, CELL),
                                       QColor(150, 205, 255 if i % 2 == 0 else 180))

            # 2.5) heatmap кольори, якщо режим активний
            if self.heatmap_mode and getattr(self.result, "level_map", None) is not None:
                lm = self.result.level_map
                if lm is not None:
                    maxv = int(lm.max())
                    if maxv <= 0:
                        maxv = 1
                    current_level = min(self.anim_step, maxv)
                    for r in range(self.grid.rows):
                        for c in range(self.grid.cols):
                            lvl = lm[r, c]
                            if 0 <= lvl <= current_level:
                                t = float(lvl) / float(maxv)
                                # від синього (близько до старту) до червоного (далі)
                                col = QColor.fromHsvF((1.0 - t) * 0.66, 1.0, 1.0)
                                x = MARGIN + c * CELL
                                y = MARGIN + r * CELL
                                p.fillRect(QRect(x, y, CELL, CELL), col)

            # 3) номери хвилі
            if self.show_numbers:
                font = p.font()
                font.setPointSize(8)
                p.setFont(font)
                # BFS: один рівень
                if self.result.level_map is not None:
                    lm = self.result.level_map
                    p.setPen(QColor(20, 20, 20))
                    for r in range(self.grid.rows):
                        for c in range(self.grid.cols):
                            if lm[r, c] >= 0:
                                x = MARGIN + c * CELL
                                y = MARGIN + r * CELL
                                p.drawText(QRect(x, y, CELL, CELL),
                                           int(Qt.AlignmentFlag.AlignCenter),
                                           str(int(lm[r, c])))
                else:
                    # BiBFS: два рівні — у різних кутах комірки
                    lms = self.result.level_map_s
                    lmt = self.result.level_map_t
                    if lms is not None or lmt is not None:
                        for r in range(self.grid.rows):
                            for c in range(self.grid.cols):
                                x = MARGIN + c * CELL
                                y = MARGIN + r * CELL
                                if lms is not None and lms[r, c] >= 0:
                                    p.setPen(QColor(10, 60, 160))  # синій
                                    p.drawText(QRect(x + 2, y + 2, CELL - 4, CELL // 2 - 2),
                                               int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop),
                                               str(int(lms[r, c])))
                                if lmt is not None and lmt[r, c] >= 0:
                                    p.setPen(QColor(160, 80, 10))  # помаранчевий
                                    p.drawText(QRect(x + 2, y + CELL // 2, CELL - 4, CELL // 2 - 2),
                                               int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom),
                                               str(int(lmt[r, c])))

            # 4) шлях
            if self.result.found and self.result.path:
                pen = QPen(QColor(220, 30, 30))
                pen.setWidth(3)
                p.setPen(pen)
                for i in range(len(self.result.path) - 1):
                    r1, c1 = self.result.path[i]
                    r2, c2 = self.result.path[i + 1]
                    x1 = MARGIN + c1 * CELL + CELL // 2
                    y1 = MARGIN + r1 * CELL + CELL // 2
                    x2 = MARGIN + c2 * CELL + CELL // 2
                    y2 = MARGIN + r2 * CELL + CELL // 2
                    p.drawLine(x1, y1, x2, y2)

        # 5) старт/фініш
        p.fillRect(QRect(MARGIN + self.start[1] * CELL, MARGIN + self.start[0] * CELL, CELL, CELL),
                   QColor(120, 240, 120))
        p.fillRect(QRect(MARGIN + self.goal[1] * CELL, MARGIN + self.goal[0] * CELL, CELL, CELL),
                   QColor(240, 120, 120))

        # 6) сітка
        p.setPen(QPen(QColor(160, 160, 160)))
        for r in range(self.grid.rows + 1):
            y = MARGIN + r * CELL
            p.drawLine(MARGIN, y, MARGIN + self.grid.cols * CELL, y)
        for c in range(self.grid.cols + 1):
            x = MARGIN + c * CELL
            p.drawLine(x, MARGIN, x, MARGIN + self.grid.rows * CELL)

    def mousePressEvent(self, e):
        if not self.grid or not self.allow_edit:
            return
        r, c = self._pos_to_rc(e.position().x(), e.position().y())
        if r is None:
            return
        mods = e.modifiers()
        if mods & Qt.KeyboardModifier.ShiftModifier:
            self.start = (r, c)
            self.update()
            return
        if mods & Qt.KeyboardModifier.ControlModifier:
            self.goal = (r, c)
            self.update()
            return
        # toggle obstacle (лише якщо це не старт/фініш)
        if (r, c) != self.start and (r, c) != self.goal:
            self.grid.toggle_obstacle(r, c)
            self.result = None  # скидаємо попередній результат
            self.update()

    # ---------- helpers ----------
    def _pos_to_rc(self, x: float, y: float):
        x -= MARGIN
        y -= MARGIN
        if x < 0 or y < 0:
            return None, None
        c = int(x // CELL)
        r = int(y // CELL)
        if not self.grid or r < 0 or r >= self.grid.rows or c < 0 or c >= self.grid.cols:
            return None, None
        return r, c

    def _total_steps(self) -> int:
        if not self.result:
            return 0
        if self.result.frontier_bi_steps is not None:
            return len(self.result.frontier_bi_steps)
        return len(self.result.frontier_by_step or [])
