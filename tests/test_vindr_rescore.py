import vindr_rescore as R


def test_rescore_format():
    r = R.rescore([{"image": "a", "peaks": [[5, 5, .4], [90, 90, .3]]}],
                  {"a": [{"box": [0, 0, 10, 10]}]}, {}, 0)
    assert r == [{"image": "a", "nodules": [{"score": .4, "subtlety": 0}], "fps": [.3]}]


def test_gate_image_sets_must_match():
    import pytest
    R.check_same_images({"a", "b"}, {"a", "b"})
    with pytest.raises(SystemExit):
        R.check_same_images({"a", "b"}, {"a"})
