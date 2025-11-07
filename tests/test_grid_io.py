import numpy as np
from graph_wave_search.core.grid import Grid

def test_grid_basic():
    g = Grid(10, 12)
    assert g.rows == 10 and g.cols == 12
    g.set_obstacle(1,1, True)
    assert g.to_matrix()[1,1] == -1
    g.toggle_obstacle(1,1)
    assert g.to_matrix()[1,1] == 0

def test_grid_random_and_io(tmp_path):
    g = Grid.random(10, 10, 0.3, seed=42)
    p = tmp_path / "g.csv"
    g.save_csv(str(p))
    g2 = Grid.load_csv(str(p))
    assert g2.to_matrix().shape == (10,10)
