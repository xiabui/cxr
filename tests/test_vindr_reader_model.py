import numpy as np
import pandas as pd

import vindr_reader_model as M


def mk(rad, *box):
    return {"rad": rad, "box": box}


def test_threshold_respects_weight_and_ties():
    f, w = np.array([.9, .8, .8, .1]), np.array([1., 1., 1., 5.])
    assert M.threshold(f, w, 0) > .9
    assert M.threshold(f, w, 1) == .9
    assert .8 < M.threshold(f, w, 2) <= .9          # không tách hai điểm bằng nhau
    assert M.threshold(f, w, 3) == .8
    assert M.threshold(f, w, 8) == 0.0


def test_reader_model_recovers_equal_performer():
    """Mô hình chép lại đúng hộp của bác sĩ bị giấu thì hiệu phải bằng 0."""
    rng = np.random.default_rng(0)
    marks, peaks, rads, dims = {}, {}, {}, {}
    for i in range(300):
        iid = str(i)
        rads[iid], dims[iid] = ["R1", "R2", "R3"], (512, 512)
        peaks[iid] = []
        if i < 200:
            x, y = rng.uniform(50, 450, 2)
            who = [r for r in rads[iid] if rng.random() < .6] or ["R1"]
            marks[iid] = [mk(r, x, y, x + 20, y + 20) for r in who]
    kinds = {i: "pos" if i in marks else "nf" for i in peaks}
    cases = M.build_cases(peaks, marks, rads, kinds, dims, 512, 14)
    for c in cases:
        c["model"] = list(c["human"])
        c["model_fp"] = [1.0] * c["human_fp"]
    pk = M.pack(cases, {(r, k): v for r in rads["0"]
                        for k, v in (("pos", 1.0), ("nf", 20.0))})
    e = M.evaluate(pk, {i: 1 for i in peaks})
    assert e["diff_1/2"] == 0 and e["diff_2/2"] == 0
    assert abs(e["fp_human"] - e["fp_model"]) < 1e-12
    ids = list(peaks)
    ci = M.bootstrap(pk, [ids[:200], [], ids[200:]], 50, 0)
    assert ci["diff_1/2"] == [0, 0]


def test_negative_weight_lowers_reader_fp_rate():
    case = [{"image": "p", "rad": "R1", "kind": "pos", "agree": [1], "human": [1.0],
             "human_fp": 1, "model": [.5], "model_fp": [.9]},
            {"image": "n", "rad": "R1", "kind": "nf", "agree": [], "human": [],
             "human_fp": 0, "model": [], "model_fp": [.6]}]
    e = M.evaluate(M.pack(case, {("R1", "pos"): 1.0, ("R1", "nf"): 9.0}), {"p": 1, "n": 1})
    assert e["fp_human"] == .1 and e["model_1/2"] == 0.0


def test_image_kinds():
    df = pd.DataFrame({"image_id": list("aabbcc"),
                       "class_name": ["Nodule/Mass", "No finding", "No finding", "No finding",
                                      "Cardiomegaly", "No finding"]})
    assert M.image_kinds(df) == {"a": "pos", "b": "nf", "c": "other"}


def test_reader_weights_by_kind_and_dropping():
    kinds, rads = {}, {}
    for k, n in (("pos", 5), ("other", 30), ("nf", 40)):
        for j in range(n):
            kinds[f"{k}{j}"], rads[f"{k}{j}"] = k, ["R8"]
    kinds["x"], rads["x"] = "nf", ["R1"]              # R1 chưa từng đọc ảnh có nốt
    sample = [i for i in kinds if i == "x" or int(i.lstrip("posthernf")) < 10]
    w, keep, dropped = M.reader_weights(kinds, rads, sample, 10)
    assert keep == ["R8"] and dropped == ["R1"]
    assert w == {("R8", "nf"): 4.0, ("R8", "other"): 3.0, ("R8", "pos"): 1.0}
    assert M.reader_weights(kinds, rads, sample, 11)[1] == []


def test_gate_nodule_images_must_be_in_peaks():
    import pytest
    df = pd.DataFrame({"image_id": ["a", "b", "c"],
                       "class_name": ["Nodule/Mass", "Nodule/Mass", "No finding"]})
    M.check_nodule_images(df, {"a", "b"})
    with pytest.raises(SystemExit):
        M.check_nodule_images(df, {"a", "c"})


def test_gate_required_readers():
    import pytest
    M.check_required(["R8", "R9", "R10", "R1"], "R8,R9,R10")
    with pytest.raises(SystemExit):
        M.check_required(["R8", "R9"], "R8,R9,R10")


def test_ref_counts_cases_and_images():
    cases = [{"image": "a", "rad": "R1", "agree": [1]}, {"image": "a", "rad": "R2", "agree": [2]},
             {"image": "b", "rad": "R1", "agree": []}]
    assert M.ref_counts(cases) == ({"1/2": 1, "2/2": 1}, 1)
