from graph_wave_search.core.neighbors import NeighborPolicy, offsets_for

def test_offsets():
    assert len(list(offsets_for(NeighborPolicy.ORTHO_4))) == 4
    assert len(list(offsets_for(NeighborPolicy.DIAG_4))) == 4
    assert len(list(offsets_for(NeighborPolicy.FULL_8))) == 8
