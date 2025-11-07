from __future__ import annotations

from pathlib import Path
from typing import Optional

from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QFileDialog, QMessageBox, QSplitter,
    QHBoxLayout, QVBoxLayout
)

from .control_panel import ControlPanel
from .experiments_panel import ExperimentsPanel, ExperimentsConfig
from .grid_view import GridView
from .results_panel import ResultsPanel

from ..core.bfs import bfs
from ..core.bibfs import bidirectional_bfs
from ..core.grid import Grid
from ..core.neighbors import NeighborPolicy
from ..services.io import export_result_csv, load_grid_csv, save_grid_csv
from ..services.run_manager import RunManager


class MainWindow(QMainWindow):
    """Головне вікно: ліва ControlPanel, праворуч Canvas+Results та слайд-панель експериментів."""
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Graph Wave Search (BFS / BiBFS)")

        # Ліва панель керування
        self.controls = ControlPanel(self)

        # Права колонка: Canvas + результати
        self.grid_view = GridView(self)
        self.results_panel = ResultsPanel(self)
        self.right_split = QSplitter(Qt.Orientation.Vertical, self)
        self.right_split.addWidget(self.grid_view)
        self.right_split.addWidget(self.results_panel)
        self.right_split.setStretchFactor(0, 8)
        self.right_split.setStretchFactor(1, 2)
        self.right_split.setSizes([600, 500])

        # Слайд-панель експериментів праворуч (спочатку схована)
        self.exp_panel = ExperimentsPanel(self)
        self.exp_container = QWidget(self)
        exp_v = QVBoxLayout(self.exp_container)
        exp_v.setContentsMargins(0, 0, 0, 0)
        exp_v.addWidget(self.exp_panel)
        self.exp_container.setMaximumWidth(0)

        right_container = QWidget(self)
        right_h = QHBoxLayout(right_container)
        right_h.setContentsMargins(0, 0, 0, 0)
        right_h.addWidget(self.right_split, 1)
        right_h.addWidget(self.exp_container, 0)

        # Головний розділювач
        self.main_split = QSplitter(self)
        self.main_split.addWidget(self.controls)
        self.main_split.addWidget(right_container)
        self.main_split.setStretchFactor(0, 0)
        self.main_split.setStretchFactor(1, 1)
        self.setCentralWidget(self.main_split)

        # Таймер анімації
        self.timer = QTimer(self)
        self.timer.setInterval(100)
        self.timer.timeout.connect(self._tick_anim)

        # Поточні об’єкти моделі
        self.grid: Optional[Grid] = None
        self.runner: Optional[RunManager] = None

        # Буфери для Save CSV (останні запуски експериментів)
        self._last_series: list[dict] = []
        self._last_rows: list[dict] = []

        self._connect()
        self._create_grid()

    # ----- Wiring -----
    def _connect(self) -> None:
        c = self.controls
        c.btn_generate.clicked.connect(self._generate)
        c.btn_clear.clicked.connect(self._clear)
        c.btn_run.clicked.connect(self._run)
        c.btn_pause.clicked.connect(self._pause_resume)
        c.btn_step.clicked.connect(self._step_manual)
        c.btn_reset_anim.clicked.connect(self._reset_anim)
        c.btn_export.clicked.connect(self._export)
        c.btn_save.clicked.connect(self._save_csv)
        c.btn_load.clicked.connect(self._load_csv)
        c.delay_ms.valueChanged.connect(self._apply_delay)
        c.show_numbers.toggled.connect(self.grid_view.set_show_numbers)
        c.heatmap_mode.toggled.connect(self.grid_view.set_heatmap_mode)
        c.btn_toggle_exp.clicked.connect(self._toggle_exp_panel)

        # Експерименти
        self.exp_panel.runRequested.connect(self._run_experiments)
        self.exp_panel.clearRequested.connect(self._clear_experiments_plot)
        self.exp_panel.saveRequested.connect(self._save_experiments_csv)
        self.exp_panel.loadRequested.connect(self._load_experiments_csv)

    def _create_grid(self) -> None:
        rows = self.controls.rows.value()
        cols = self.controls.cols.value()
        self.grid = Grid(rows, cols)
        self.grid_view.set_grid(self.grid)
        self.runner = RunManager(self.grid)
        self.results_panel.set_result(None)

    # ----- Операції з сіткою / запуск пошуку -----
    def _generate(self) -> None:
        rows = self.controls.rows.value()
        cols = self.controls.cols.value()
        density = self.controls.density.value()
        seed = self.controls.seed.value()
        self.grid = Grid.random(rows, cols, density, seed)
        self.grid.set_obstacle(0, 0, blocked=False)
        self.grid.set_obstacle(self.grid.rows - 1, self.grid.cols - 1, blocked=False)
        self.grid_view.set_grid(self.grid)
        self.runner = RunManager(self.grid)
        self.results_panel.set_result(None)

    def _clear(self) -> None:
        rows = self.controls.rows.value()
        cols = self.controls.cols.value()
        self.grid = Grid(rows, cols)
        self.grid_view.set_grid(self.grid)
        self.runner = RunManager(self.grid)
        self.results_panel.set_result(None)

    def _policy(self) -> NeighborPolicy:
        return NeighborPolicy[self.controls.policy.currentText()]

    def _apply_delay(self) -> None:
        self.timer.setInterval(self.controls.delay_ms.value())

    def _run(self) -> None:
        if not self.grid or not self.runner:
            return
        algo = self.controls.algo.currentText()
        policy = self._policy()
        allow_cut = self.controls.allow_corner_cut.isChecked()

        self.grid_view.allow_edit = False
        res = self.runner.run(
            self.grid_view.start, self.grid_view.goal, algo, policy,
            allow_corner_cut=allow_cut, on_finish=self._on_finish
        )
        self.grid_view.set_result(res)
        self.results_panel.set_result(res)
        self.grid_view.reset_animation()
        self._apply_delay()
        self.timer.start()

    def _on_finish(self, _res) -> None:
        pass

    def _tick_anim(self) -> None:
        finished = self.grid_view.step_once()
        self.results_panel.update_step(self.grid_view.anim_step)
        if finished:
            self.timer.stop()
            self.grid_view.allow_edit = True

    def _pause_resume(self) -> None:
        if self.timer.isActive():
            self.timer.stop(); return
        if self.grid_view.is_finished():
            return
        self._apply_delay()
        self.timer.start()

    def _step_manual(self) -> None:
        if self.timer.isActive():
            self.timer.stop()
        finished = self.grid_view.step_once()
        self.results_panel.update_step(self.grid_view.anim_step)
        if finished:
            self.grid_view.allow_edit = True

    # ----- I/O для однієї сітки -----
    def _export(self) -> None:
        if not self.grid_view.result:
            QMessageBox.information(self, "Експорт", "Спершу виконайте пошук.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Зберегти CSV",
            str(Path.cwd() / "data" / "experiments" / "result.csv"),
            "CSV (*.csv)"
        )
        if not path:
            return
        algo = self.controls.algo.currentText()
        policy = self.controls.policy.currentText()
        seed = self.controls.seed.value()
        export_result_csv(path, self.grid_view.result, algo, policy, self.grid.rows, self.grid.cols, seed)
        QMessageBox.information(self, "Експорт", f"Збережено: {path}")

    def _save_csv(self) -> None:
        if not self.grid:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Зберегти матрицю",
            str(Path.cwd() / "data" / "samples" / "grid.csv"),
            "CSV (*.csv)"
        )
        if not path:
            return
        save_grid_csv(path, self.grid)

    def _load_csv(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Відкрити матрицю",
            str(Path.cwd() / "data" / "samples"),
            "CSV (*.csv)"
        )
        if not path:
            return
        g = load_grid_csv(path)
        self.grid = g
        self.grid_view.set_grid(g)
        self.runner = RunManager(g)
        self.results_panel.set_result(None)

    def _reset_anim(self) -> None:
        self.timer.stop()
        self.grid_view.reset_animation()
        self.results_panel.update_step(0)
        self.grid_view.allow_edit = True

    # ----- Слайдер правої панелі -----
    def _toggle_exp_panel(self) -> None:
        shown = self.exp_container.maximumWidth() > 0
        target = 0 if shown else 800
        anim = QPropertyAnimation(self.exp_container, b"maximumWidth", self)
        anim.setDuration(220)
        anim.setStartValue(self.exp_container.maximumWidth())
        anim.setEndValue(target)
        anim.start()
        self._exp_anim = anim  # тримаємо посилання, щоб анімацію не знищив GC
        self.controls.btn_toggle_exp.setText("❮ Experiments" if target else "❯ Experiments")

    # ----- Експерименти: запуск і збір метрик -----
    def _run_experiments(self, cfg: ExperimentsConfig) -> None:
        """
        Для кожної серії (algo, policy) і кожного N:
          - запускаємо trials прогонів з seed = 0..trials-1;
          - підраховуємо solved_count та середнє за обраною метрикою:
            * distance: усереднюємо тільки по solved;
            * time_ms/expansions: за прапорцем only_solved_avg.
          - зберігаємо «сирі» рядки для подальшого Save CSV.
        """
        import os
        os.makedirs(Path.cwd() / "data" / "experiments", exist_ok=True)
        out_csv = str(Path.cwd() / "data" / "experiments" / "experiments.csv")

        # Які серії будувати
        want: list[tuple[str, NeighborPolicy]] = []
        if cfg.use_bfs:
            if cfg.use_ortho4: want.append(("BFS",   NeighborPolicy.ORTHO_4))
            if cfg.use_diag4:  want.append(("BFS",   NeighborPolicy.DIAG_4))
            if cfg.use_full8:  want.append(("BFS",   NeighborPolicy.FULL_8))
        if cfg.use_bibfs:
            if cfg.use_ortho4: want.append(("BiBFS", NeighborPolicy.ORTHO_4))
            if cfg.use_diag4:  want.append(("BiBFS", NeighborPolicy.DIAG_4))
            if cfg.use_full8:  want.append(("BiBFS", NeighborPolicy.FULL_8))

        sizes = list(range(cfg.size_min, cfg.size_max + 1, cfg.size_step))
        allow_cut = self.controls.allow_corner_cut.isChecked()

        series: list[dict] = []
        last_rows: list[dict] = []

        for algo, policy in want:
            xs: list[int] = []
            ys: list[float] = []
            solved_list: list[int] = []
            total_list: list[int] = []

            for n in sizes:
                vals_all: list[float] = []
                vals_solved: list[float] = []
                solved_cnt = 0

                for seed in range(cfg.trials):
                    g = Grid.random(n, n, cfg.density, seed)
                    start, goal = (0, 0), (n - 1, n - 1)
                    g.set_obstacle(*start, blocked=False)
                    g.set_obstacle(*goal, blocked=False)

                    if algo == "BFS":
                        res = bfs(g, start, goal, policy, collect_frontiers=False, allow_corner_cut=allow_cut)
                    else:
                        res = bidirectional_bfs(g, start, goal, policy, collect_frontiers=False, allow_corner_cut=allow_cut)

                    # Вибір метрики для поточного прогону
                    if cfg.metric == "time_ms":
                        v = float(res.elapsed_ms)
                    elif cfg.metric == "expansions":
                        v = float(res.expansions)
                    else:
                        v = float(res.distance if res.found else -1)

                    vals_all.append(v)
                    if res.found:
                        solved_cnt += 1
                        if cfg.metric == "distance":
                            vals_solved.append(float(res.distance))
                        else:
                            vals_solved.append(v)

                    # «Сирий» запис (для Save CSV)
                    last_rows.append({
                        "rows": n, "cols": n, "density": cfg.density, "seed": seed,
                        "algo": algo, "policy": policy.name, "allow_corner_cut": allow_cut,
                        "found": res.found, "distance_steps": res.distance,
                        "vertices_in_path": (len(res.path) if (res.found and res.path) else 0),
                        "expansions": res.expansions, "elapsed_ms": f"{res.elapsed_ms:.3f}",
                    })
                    # За потреби також одразу апендимо у загальний CSV:
                    export_result_csv(out_csv, res, algo, policy.name, n, n, seed)

                # Агрегація по N
                if cfg.metric == "distance":
                    # distance — середнє лише по solved
                    avg = (sum(vals_solved) / len(vals_solved)) if vals_solved else -1
                else:
                    if cfg.only_solved_avg:
                        avg = (sum(vals_solved) / len(vals_solved)) if vals_solved else -1
                    else:
                        # середнє по всіх прогонів (unsolved допускаються)
                        avg = (sum(vals_all) / len(vals_all)) if vals_all else -1

                xs.append(n)
                ys.append(avg)
                solved_list.append(solved_cnt)
                total_list.append(cfg.trials)

            series.append({
                "label": f"{algo} {policy.name}",
                "xs": xs,
                "ys": ys,
                "solved": solved_list,
                "total": total_list,
            })

        # Кеш для Save CSV та відмальовування
        self._last_series = series
        self._last_rows = last_rows
        self.exp_panel.show_results(series, ylabel=cfg.metric)

    def _clear_experiments_plot(self) -> None:
        self._last_series = []
        self._last_rows = []

    def _save_experiments_csv(self) -> None:
        if not self._last_rows:
            QMessageBox.information(self, "Save CSV", "Немає даних останнього запуску.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Зберегти результати експериментів",
            str(Path.cwd() / "data" / "experiments" / "experiments.csv"),
            "CSV (*.csv)"
        )
        if not path:
            return

        import csv
        need_header = True
        try:
            with open(path, "r", encoding="utf-8"):
                need_header = False
        except FileNotFoundError:
            need_header = True

        with open(path, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if need_header:
                w.writerow([
                    "rows","cols","density","seed","algo","policy","allow_corner_cut",
                    "found","distance_steps","vertices_in_path","expansions","elapsed_ms"
                ])
            for r in self._last_rows:
                w.writerow([
                    r["rows"], r["cols"], r["density"], r["seed"], r["algo"], r["policy"],
                    r["allow_corner_cut"], r["found"], r["distance_steps"],
                    r["vertices_in_path"], r["expansions"], r["elapsed_ms"]
                ])
        QMessageBox.information(self, "Save CSV", f"Збережено: {path}")

    def _load_experiments_csv(self) -> None:
        """
        Агрегуємо існуючий CSV у серії для поточно обраної метрики.
        Відновлюємо також solved_rate (solved/total) по кожному N.
        """
        path, _ = QFileDialog.getOpenFileName(
            self, "Відкрити результати експериментів",
            str(Path.cwd() / "data" / "experiments"),
            "CSV (*.csv)"
        )
        if not path:
            return

        import csv
        from collections import defaultdict

        metric = self.exp_panel.metric.currentText()

        # buckets[(algo, policy)][n] -> список значень метрики
        buckets_vals: defaultdict[tuple, dict[int, list[float]]] = defaultdict(lambda: defaultdict(list))
        # buckets_found[(algo, policy)][n] -> (solved_cnt, total_cnt)
        buckets_found: defaultdict[tuple, dict[int, list[int]]] = defaultdict(lambda: defaultdict(lambda: [0, 0]))

        with open(path, "r", encoding="utf-8") as f:
            def _to_float(x):
                try:
                    return float(x)
                except (TypeError, ValueError):
                    return None

            r = csv.DictReader(f)
            for row in r:
                algo = row["algo"]
                policy = row["policy"]
                n = int(row["rows"])
                found = (row.get("found", "False") in ("True", "true", "1"))

                if metric == "time_ms":
                    val = _to_float(row.get("elapsed_ms"))
                    if val is not None:
                        buckets_vals[(algo, policy)][n].append(val)
                elif metric == "expansions":
                    val = _to_float(row.get("expansions"))
                    if val is not None:
                        buckets_vals[(algo, policy)][n].append(val)
                else:
                    v_raw = row.get("distance_steps")
                    try:
                        v = int(v_raw)
                    except (TypeError, ValueError):
                        v = -1
                    if v >= 0:  # distance лише для solved
                        buckets_vals[(algo, policy)][n].append(float(v))

                st = buckets_found[(algo, policy)][n]
                st[1] += 1
                if found:
                    st[0] += 1

        series = []
        for (algo, policy), by_n in buckets_vals.items():
            xs: list[int] = []
            ys: list[float] = []
            solved_list: list[int] = []
            total_list: list[int] = []
            for n in sorted(by_n.keys()):
                vals = by_n[n]
                xs.append(n)
                ys.append(sum(vals) / len(vals) if vals else -1.0)
                s, t = buckets_found[(algo, policy)][n]
                solved_list.append(int(s)); total_list.append(int(t))
            series.append({
                "label": f"{algo} {policy}",
                "xs": xs, "ys": ys, "solved": solved_list, "total": total_list
            })

        self._last_series = series
        self._last_rows = []  # не перезаписуємо CSV при load
        self.exp_panel.show_results(self._last_series, ylabel=metric)
