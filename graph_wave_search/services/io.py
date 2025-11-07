from __future__ import annotations
from typing import Any, Dict
import json
import csv
from pathlib import Path
from ..core.grid import Grid
from ..core.types import SearchResult


def save_config(path: str, cfg: Dict[str, Any]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def load_config(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def export_result_csv(path: str, res: SearchResult, algo: str, policy: str,
                      rows: int, cols: int, seed: int | None) -> None:
    p = Path(path)
    header = ["rows", "cols", "algorithm", "policy", "seed",
              "found", "distance_steps", "vertices_in_path",
              "expansions", "elapsed_ms", "path"]
    write_header = not p.exists()
    with p.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if write_header:
            w.writerow(header)
        vertices = len(res.path) if (res.path and res.found) else 0
        w.writerow([rows, cols, algo, policy, seed, res.found,
                    res.distance, vertices,
                    res.expansions, f"{res.elapsed_ms:.3f}",
                    ";".join(map(str, res.path))])


def save_grid_csv(path: str, g: Grid) -> None:
    g.save_csv(path)


def load_grid_csv(path: str) -> Grid:
    return Grid.load_csv(path)
