from dataclasses import dataclass
from typing import List, Tuple, Optional
import numpy as np

Coord = Tuple[int, int]

@dataclass
class SearchResult:
    found: bool
    path: List[Coord]
    distance: int
    expansions: int
    elapsed_ms: float
    visited_mask: np.ndarray                # сумарне відвідування (для BFS і BiBFS)
    frontier_by_step: List[List[Coord]]     # лишається для BFS

    # --- нове: для покращеної візуалізації/метрик ---
    level_map: Optional[np.ndarray] = None          # BFS: номер хвилі від старту
    # BiBFS-специфічне:
    visited_mask_s: Optional[np.ndarray] = None
    visited_mask_t: Optional[np.ndarray] = None
    level_map_s: Optional[np.ndarray] = None        # хвилі від Start
    level_map_t: Optional[np.ndarray] = None        # хвилі від Goal
    frontier_bi_steps: Optional[List[tuple[List[Coord], List[Coord]]]] = None  # (S, T)
