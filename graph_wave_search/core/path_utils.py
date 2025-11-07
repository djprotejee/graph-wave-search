from __future__ import annotations
from typing import List, Tuple
import numpy as np

Coord = Tuple[int, int]

def _is_nil(p: np.ndarray) -> bool:
    # p очікується як shape (2,)
    return int(p[0]) == -1 and int(p[1]) == -1

def reconstruct_path(parent: np.ndarray, start: Coord, goal: Coord) -> List[Coord]:
    """
    parent: np.ndarray shape (rows, cols, 2), де (-1,-1) = немає батька
    """
    path: List[Coord] = []
    # якщо у goal немає батька і це не одночасно старт
    if _is_nil(parent[goal]) and start != goal:
        return path

    cur = goal
    while True:
        path.append(cur)
        if cur == start:
            break
        pr = parent[cur]
        if _is_nil(pr):
            # розрив шляху
            return []
        cur = (int(pr[0]), int(pr[1]))
    path.reverse()
    return path

def join_paths(meet: Coord, parent_s: np.ndarray, parent_t: np.ndarray,
               start: Coord, goal: Coord) -> List[Coord]:
    """
    Склеює шлях: start -> ... -> meet -> ... -> goal
    parent_s — батьки для пошуку зі start
    parent_t — батьки для пошуку з goal (у напрямку до goal)
    """
    # частина зліва: start -> meet (включно)
    left = reconstruct_path(parent_s, start, meet)

    # частина справа: meet -> goal (через parent_t, які ведуть у бік goal)
    right: List[Coord] = []
    cur = meet
    while cur != goal:
        pr = parent_t[cur]
        if _is_nil(pr):
            right = []
            break
        nxt = (int(pr[0]), int(pr[1]))
        right.append(nxt)
        cur = nxt

    # left вже містить meet; right — послідовність від meet до goal (у правильному порядку)
    return left + right
