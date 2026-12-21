#!/usr/bin/env python3
"""Houses: stance bands, one-step movement, succession. Run: python3 tests/test_houses.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "python"))
import houses as hs


def test_distance_and_bands():
    assert hs.sector_distance(0, 7) == 1 and hs.sector_distance(1, 5) == 4
    assert [hs.stance_for_distance(d) for d in range(5)] == ["allied", "allied", "wavering", "hostile", "hostile"]


def test_start_stance_follows_offset():
    for off, want in ((0, "allied"), (1, "allied"), (2, "wavering"), (3, "hostile")):
        h = hs.House("h", 2, 100, (2 + off) % 8)
        h.start()
        assert h.stance == want, (off, h.stance)


def test_stance_moves_one_step():
    h = hs.House("h", 0, 100, 0)
    h.start()
    assert h.stance == "allied"
    assert h.update(4) == "wavering"          # head now opposite: allied -> wavering, not hostile yet
    assert h.update(4) == "hostile"
    assert h.update(0) == "wavering"          # recovers one step at a time
    assert h.update(0) == "allied"


def test_army_gap_leans_harder():
    h = hs.House("h", 0, 100, 1, army_gap=3)
    h.start()
    assert h.stance == "allied"
    assert h.update(1, army_sector=4) == "wavering"     # distance 1 + 1 = 2


def test_succession():
    h = hs.House("h", 0, 100, 0, successors=[hs.Successor(1, 3, 1, in_army=True), hs.Successor(2, 2, -1)])
    assert h.head_dies() == "inherited" and h.stance == "allied" and h.head_uid == 1
    assert h.head_dies() == "recomputed" and h.stance == "wavering" and h.head_sector == 6
    assert h.head_dies() is None


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
