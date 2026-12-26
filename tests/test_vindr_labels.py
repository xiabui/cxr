import itertools

import vindr_label_audit as A
import vindr_labels as L


def mk(rad, *box):
    return {"rad": rad, "box": box}


def test_n_rad_counts_readers_not_boxes():
    c = L.cluster([mk("R1", 0, 0, 10, 10), mk("R1", 1, 1, 11, 11), mk("R2", 0, 1, 10, 11)])
    assert len(c) == 1 and c[0]["n_rad"] == 2 and c[0]["n_box"] == 3


def test_concentric_low_iou_merges_only_within_size_ratio():
    a, b = (0, 0, 20, 20), (4.6, 4.6, 15.4, 15.4)       # IoU 0,29; tỉ lệ 1,85
    assert L.iou(a, b) < 0.3 and L.same_lesion(a, b)
    assert not L.same_lesion(a, (6, 6, 14, 14))         # tỉ lệ 2,5


def test_cluster_does_not_chain_and_ignores_order():
    ms = [mk("R1", 0, 0, 10, 10), mk("R2", 5, 0, 15, 10), mk("R3", 10, 0, 20, 10)]
    res = [L.cluster(list(p)) for p in itertools.permutations(ms)]
    assert all(r == res[0] for r in res) and sorted(c["n_rad"] for c in res[0]) == [1, 2]


def test_region_box_is_split_out():
    nod, reg = L.split_regions([mk("R1", 0, 0, 100, 100), mk("R2", 10, 10, 20, 20),
                                mk("R2", 60, 60, 70, 70)])
    assert len(reg) == 1 and reg[0]["rad"] == "R1" and len(nod) == 2


def test_two_readers_on_one_small_nodule_do_not_make_a_region():
    nod, reg = L.split_regions([mk("R1", 0, 0, 40, 40), mk("R2", 15, 15, 25, 25),
                                mk("R3", 15, 15, 26, 26)])
    assert not reg and len(nod) == 3


def test_match_points_nearest_region_and_fp():
    best, fps = L.match_points([(9, 5, .9), (50, 50, .8), (200, 200, .7)],
                               [(0, 0, 10, 10), (7, 0, 13, 10)], 0, [(40, 40, 60, 60)])
    assert best == [0.0, .9] and fps == [.7]


def test_old_rule_gate_detects_change():
    marks = {"a": [mk("R1", 0, 0, 100, 100), mk("R2", 0, 0, 90, 100)]}
    gt = {"a": [{"box": [0, 0, 47.5, 50], "n_rad": 2}]}
    assert A.old_rule_matches(marks, gt, {"a": (200, 200)}, 100) == []
    gt["a"][0]["n_rad"] = 1
    assert A.old_rule_matches(marks, gt, {"a": (200, 200)}, 100) == ["a"]
