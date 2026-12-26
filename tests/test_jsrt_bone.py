import argparse
import json

import cv2
import numpy as np
import pytest
import jsrt_bone_analysis as J
import jsrt_bone_index as I


def chest(lung_bright):
    im = np.full((512, 512), 180, np.uint8)
    im[100:420, 80:210] = im[100:420, 300:430] = 60
    bone = np.zeros_like(im)
    for y in range(120, 420, 60):
        bone[y:y + 14, 60:450] = 40
    s, b = im + bone, im
    return (255 - s, 255 - b) if lung_bright else (s, b)


def test_bone_is_positive_under_both_conventions():
    for lb in (False, True):
        m = I.bone_map(*chest(lb))
        assert m[126, 120] == 40 and m[155, 120] == 0


def test_rank_high_on_rib_low_between_ribs():
    m = I.bone_map(*chest(True))
    lung = np.zeros((512, 512), bool)
    lung[100:420, 80:210] = lung[100:420, 300:430] = True
    k = I.kernel(0, 7)
    assert I.rank_at(m, lung, 120, 127, k) > .9
    assert I.rank_at(m, lung, 120, 157, k) < .5


def test_ring_excludes_nodule():
    m = np.zeros((512, 512), np.float32)
    cv2.circle(m, (150, 200), 6, 100, -1)
    assert abs(cv2.filter2D(m, cv2.CV_32F, I.kernel(8, 16))[200, 150]) < 1e-3


def test_shift_detects_translation_not_polarity():
    rng = np.random.default_rng(0)
    a = cv2.GaussianBlur(rng.uniform(0, 255, (512, 512)).astype(np.float32), (0, 0), 4)
    a = cv2.normalize(a, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    assert I.shift_between(a, 255 - a) < .5
    assert abs(I.shift_between(a, np.roll(a, 8, 1)) - 8) < 1


def test_exclude_drops_the_nodule_from_reference():
    m = np.zeros((512, 512), np.float32)
    cv2.circle(m, (150, 200), 10, 100, -1)  # xương chỉ nằm trên nốt
    lung = np.zeros((512, 512), bool)
    lung[100:420, 80:430] = True
    k = I.kernel(0, 7)
    assert I.rank_at(m, lung, 150, 200, k) < 1
    assert I.rank_at(m, lung, 150, 200, k, exclude=14) == 1.0
    assert I.rank_at(m, lung, 150, 200, k) == I.rank_at(m, lung, 150, 200, k, exclude=0.0)


def test_empty_reference_gives_nan():
    m = np.zeros((512, 512), np.float32)
    lung = np.zeros((512, 512), bool)
    lung[198:203, 148:153] = True
    assert np.isnan(I.rank_at(m, lung, 150, 200, I.kernel(0, 7), exclude=14))


def _scores_file(path, seed):
    data = {"seed": seed, "images": [
        {"image": "a", "nodules": [{"score": .9}], "fps": [.5]},
        {"image": "b", "nodules": [], "fps": [.1]}]}
    path.write_text(json.dumps(data))


def test_main_rejects_arms_with_different_seeds(tmp_path):
    _scores_file(tmp_path / "plain_s0.json", 0)
    _scores_file(tmp_path / "unet_s0.json", 1)
    a = argparse.Namespace(index=str(tmp_path / "missing.csv"),
                           plain=str(tmp_path / "plain_s*.json"),
                           unet=str(tmp_path / "unet_s*.json"),
                           B=10, seed=0, out=str(tmp_path / "out.json"))
    with pytest.raises(SystemExit):
        J.main(a)


def test_analysis_recovers_planted_interaction():
    """Khử xương chỉ cứu nốt bị che: gain dương, detect âm."""
    rng = np.random.default_rng(1)
    n = 247
    z = np.full(n, np.nan)
    z[:154] = rng.normal(size=154)
    cov = np.column_stack([z, rng.integers(1, 6, n), rng.normal(size=n)]).astype(float)
    cov[154:] = np.nan
    fps = [np.array([.5, .2]) for _ in range(n)]
    def arm(p):
        s = np.full(n, np.nan)
        s[:154] = np.where(rng.random(154) < p, .9, .1)
        return s, fps
    plain = [arm(np.where(z[:154] > 0, .2, .7)) for _ in range(5)]
    unet = [arm(np.full(154, .7)) for _ in range(5)]
    r = J.analyse(plain, unet, cov, 200, 0)
    assert r["detect"]["ci95"][1] < 0 < r["gain"]["ci95"][0]


def _lung_scene():
    yy, xx = np.mgrid[0:512, 0:512]
    img = np.full((512, 512), 235, np.uint8)             # không khí ngoài, nối mép ảnh
    img[40:480, 40:472] = 60                             # thân tối
    ell = np.zeros((512, 512), bool)
    for cx in (160, 352):
        ell |= ((xx - cx) / 50.0) ** 2 + ((yy - 260) / 120.0) ** 2 <= 1
    img[ell] = 170
    return img, ell


def test_lungs_only_selects_just_the_two_lungs():
    img, ell = _lung_scene()
    m = I.lungs_only(img)
    assert m is not None
    for sl in (slice(0, 256), slice(256, 512)):
        e = ell[:, sl]
        assert (m[:, sl] & e).sum() / e.sum() > .9
    near = cv2.dilate(ell.astype(np.uint8), I.ellipse(9)) > 0
    assert (m & ~near).sum() / m.sum() < .01


def test_lungs_only_none_on_black_image():
    assert I.lungs_only(np.zeros((512, 512), np.uint8)) is None


def test_covariates_drop_nan_rows_before_standardising():
    rows = [{"image": "a", "bone_disc": "1", "subtlety": "1", "diameter_mm": "10", "in_lung": "1"},
            {"image": "b", "bone_disc": "3", "subtlety": "1", "diameter_mm": "10", "in_lung": "1"},
            {"image": "c", "bone_disc": "nan", "subtlety": "1", "diameter_mm": "10", "in_lung": "1"}]
    c = J.covariates(["a", "b", "c"], rows, "bone_disc")
    assert np.allclose(c[:2, 0], [-1, 1]) and np.isnan(c[2]).all()
