# Đo lại mức tăng nhờ khử xương với mặt nạ phổi đúng: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Biết mức tăng +2,9 điểm CPM trên JSRT còn lại bao nhiêu khi mặt nạ phổi đúng, và khử xương có giúp trên VinDr khi mặt nạ đúng hay không.

**Architecture:** Giữ nguyên U-Net, blend, backbone, head và lịch huấn luyện của R1; chỉ đổi mặt nạ lúc trộn kênh khử xương. Bốn nhánh chạy lại trên cùng một máy, cùng hạt giống, rồi so bằng bootstrap hai tầng.

**Tech Stack:** Python, PyTorch 2.5.1+cu121, transformers 4.46.3, OpenCV, NumPy, pytest; RTX 3060 6 GB trên WSL2.

**Spec:** `docs/superpowers/specs/2026-12-26-ket-qua-hai-buoc-cpu.md`, mục đính chính B.

## Global Constraints

- **Chưa được chạy GPU.** Nhiệm vụ 1–2 chỉ dùng CPU. Nhiệm vụ 3 trở đi chỉ bắt đầu khi tác giả đồng ý rõ ràng.
- Không gửi thư, không push, không sửa `src/`, không ghi đè file kết quả nào của R1. Mọi tag mới bắt đầu bằng `mk`.
- Không đổi phiên bản torch hay transformers trên máy chủ.
- Không tắt chương trình nào của tác giả trên máy chủ. GPU bận thì hỏi.
- Bootstrap lấy mẫu theo ảnh, tính lại ngưỡng mỗi lần, cùng chỉ số ảnh cho mọi nhánh.
- Commit kết thúc bằng `Co-Authored-By: Claude Code <noreply@anthropic.com>`.

---

## Thiết kế, chốt trước khi chạy

### Bốn nhánh

| Nhánh | Kênh thứ hai | Trả lời câu gì |
|---|---|---|
| `plain` | lặp ảnh gốc | mốc |
| `old` | mặt nạ R1 | tái lập R1 trên cùng máy |
| `fixed` | chỉ hai lá phổi (`lungs_only`) | **câu hỏi chính** |
| `full` | khử xương toàn ảnh | có cần mặt nạ không |

Phải chạy lại cả `plain` và `old`: máy chủ đã dựng lại, từng lần chạy lệch tới khoảng 2 điểm so với bản gốc, nên không được so nhánh mới với file điểm cũ.

Mặt nạ `fixed` dùng nguyên quy tắc đã chốt trong `jsrt_bone_index.py`. **Không chỉnh nó theo kết quả.** Giữ đủ 247 ảnh, kể cả JPCLN034 và JPCLN036 có viền phim.

### Đã kiểm bằng CPU ngày 26/12

- Nhánh `old` do mã mới sinh ra lệch kênh `images_bs` của R1 tối đa 1 mức xám trên cả 247 ảnh. Mã mới tái lập đúng R1.
- `lungs_only` tách được 247/247 ảnh JSRT; kênh `fixed` khác `old` ở cả 247 ảnh.
- Tâm nốt nằm trong mặt nạ: `old` 121/154, `fixed` 123/154. **Mặt nạ đúng chỉ đưa thêm rất ít nốt vào vùng khử xương**, và 31 nốt vẫn ở ngoài. Vì vậy cần nhánh `full`.

- Toàn bộ mã trong kế hoạch đã dựng thử trên bản sao: 34 test đạt, các cờ chạy được trên máy chủ, chưa huấn luyện gì.
- `mask_effect.py` chạy trên điểm R1 ra đúng +2,92, khoảng hai tầng [+0,1; +5,5], khớp `twolevel_ci.py`. Với 1.000 lần lấy mẫu, cận dưới trôi tới +0,4, nên mặc định là **10.000 lần, hạt giống 0**. Không đổi hai số này sau khi xem kết quả.

### Đại lượng và quy tắc quyết định

- **Chính (JSRT):** CPM(`fixed`) − CPM(`plain`), 10 hạt giống (0–9), 10-fold, khoảng 95% **hai tầng**. Bản R1 theo cùng cách tính là +2,9 [+0,1; +5,5].
- **Phụ:** `fixed` − `old`; `full` − `plain`; `old` − `plain`.
- **Ngoài (VinDr):** `fixed` − `plain`, 5 hạt giống, biên 21 px, **trên 1.142 ảnh mà `lungs_only` tách được phổi**. Kèm số trên đủ 1.426 ảnh; ở 284 ảnh còn lại nhánh `fixed` dùng ảnh gốc.
- Không báo cáo phân tầng theo độ khó. Bài đã kết luận cỡ mẫu này không đủ cho việc đó.

| Kết quả chính | Việc làm với bài |
|---|---|
| Khoảng nằm trên 0 | Giữ khẳng định. Thay câu "We have not measured the gain with a corrected mask" bằng số mới |
| Khoảng chứa 0 | Viết: mức tăng của quy trình R1 là thật, nhưng **chưa chứng minh được khi mặt nạ đúng**. Bàn lại tiêu đề, tóm tắt và Kết luận với tác giả |
| Khoảng nằm dưới 0 | Như trên, và rút khẳng định khử xương có lợi |

Với `fixed` − `old`: khoảng chứa 0 chỉ có nghĩa "không phân biệt được", không phải "như nhau". Phép đối chứng rò rỉ tương tự có khoảng rộng khoảng ±1,5 điểm với 5 hạt giống, nên khác biệt nhỏ hơn mức đó có thể không thấy được.

Mọi nhánh đều được báo cáo, kể cả khi không thuận. Không đổi đại lượng chính sau khi xem số. Không dừng sớm và không thêm hạt giống vì kết quả sát 0.

### Vì sao 10 hạt giống

R1 dùng 5. Tăng lên 10 giảm phần nhiễu huấn luyện khoảng 30%. Phần bất định còn lại chủ yếu do 247 ảnh, và thêm hạt giống không giảm được phần này.

### Ngoài phạm vi

- **ResNet-34** vẫn dùng mặt nạ cũ. Chạy lại 16 hạt giống mất khoảng 2 ngày, và kết quả ở đó vốn đã là "chưa chứng minh được". Bài phải nói rõ điều này.
- **Đối chứng rò rỉ với mặt nạ đúng** chỉ làm nếu kết quả chính nằm trên 0: 10 lần chạy, khoảng 2 giờ, cần kế hoạch bổ sung.

### Thời gian máy (đo từ log cũ, không phải ước đoán)

| Phần | Số lần | Mỗi lần | Tổng |
|---|---|---|---|
| Sinh kênh, đặc trưng | 4 bộ | dưới 1 phút | vài phút |
| JSRT 10-fold | 40 | 9–11 phút | 6–7,5 giờ |
| VinDr | 20 | khoảng 5,5 phút, cộng huấn luyện head | 2–2,5 giờ |

Chạy qua một đêm. Bị ngắt thì chạy lại cùng lệnh.

---

### Task 1: Mặt nạ, bảng so sánh và test (CPU)

**Files:**
- Create: `bs_mask.py`, `mask_effect.py`
- Test: `tests/test_bs_mask.py`

**Interfaces:**
- Consumes: `lungs_only(img8)` từ `jsrt_bone_index.py`; `suppress_image`, `estimate_lung_mask`, `load_bs_model` từ `src/bone_suppression.py`; `load_scores`, `evaluate` từ `bootstrap_ci.py`.
- Produces: `bs_mask.channel(net, img8, device, size, kind, blend=0.7) -> uint8`; `mask_effect.contrast_table(runs, B, seed) -> dict`; thư mục `data/jsrt/processed/mk_{old,fixed,full}`.

- [ ] **Step 1: Viết test**

```python
import numpy as np
import pytest

import bs_mask as M
import mask_effect as E


def test_blend_matches_r1_formula():
    im = np.full((8, 8), 100, np.uint8)
    out = M.blend_channel(im, np.zeros((8, 8), np.float32), np.ones((8, 8), np.float32))
    assert abs(int(out[0, 0]) - 30) <= 1                 # 0,7*0 + 0,3*100


def test_outside_mask_keeps_original():
    im = np.arange(64, dtype=np.uint8).reshape(8, 8)
    m = np.zeros((8, 8), np.float32)
    m[:, :4] = 1
    out = M.blend_channel(im, np.ones((8, 8), np.float32), m)
    assert np.abs(out[:, 4:].astype(int) - im[:, 4:]).max() <= 1
    assert (out[:, :4] > im[:, :4]).all()


def test_no_mask_returns_original_copy():
    im = np.arange(64, dtype=np.uint8).reshape(8, 8)
    out = M.blend_channel(im, np.ones((8, 8), np.float32), None)
    assert (out == im).all() and out is not im


def test_full_mask_and_unknown_kind():
    assert M.make_mask(np.zeros((4, 4), np.uint8), "full").min() == 1
    with pytest.raises(ValueError):
        M.make_mask(np.zeros((4, 4), np.uint8), "khac")


def test_verdict():
    assert E.verdict([0.1, 2]) == "duong"
    assert E.verdict([-2, -0.1]) == "am"
    assert E.verdict([-0.1, 2]).startswith("chua")


def test_contrast_sign_and_pairing():
    rng = np.random.default_rng(1)
    def arm(shift):
        return [[(np.array([min(1, x + shift)]), np.array([0]), np.array([.5, .4]))
                 for x in rng.uniform(.3, .5, 40)] for _ in range(3)]
    runs = {"plain": arm(0), "old": arm(0), "fixed": arm(.6), "full": arm(0)}
    t = E.contrast_table(runs, 50)["contrasts"]
    assert t["fixed-plain"]["verdict"] == "duong" and t["fixed-plain"]["n_positive"] == 3
    same = {a: runs["plain"] for a in E.ARMS}
    assert E.contrast_table(same, 20)["contrasts"]["fixed-old"]["ci_two_level"] == [0, 0]
```

- [ ] **Step 2: Chạy, phải hỏng**

Run: `rtk proxy python3 -m pytest -q tests/test_bs_mask.py`
Expected: FAIL, `ModuleNotFoundError: No module named 'bs_mask'`

- [ ] **Step 3: Tạo `bs_mask.py`**

```python
"""bs_mask.py — kênh khử xương với ba kiểu mặt nạ, CÙNG một U-Net và cùng blend.

    python bs_mask.py --out-root data/jsrt/processed/mk        # sinh kênh JSRT

  old   : estimate_lung_mask của src, đúng như bài R1
  fixed : lungs_only (chỉ hai lá phổi), làm mềm biên y như old
  full  : không mặt nạ, khử xương toàn ảnh
Không sửa src/: mọi kết quả R1 phụ thuộc vào nó.
"""
import argparse
import glob
import json
import os

import cv2
import numpy as np

KINDS = ("old", "fixed", "full")


def make_mask(img8, kind):
    """Mặt nạ mềm [0,1], hoặc None nếu lungs_only không tách được phổi."""
    if kind == "old":
        from src.bone_suppression import estimate_lung_mask
        return estimate_lung_mask(img8.astype(np.float32) / 255.0)
    if kind == "full":
        return np.ones(img8.shape, np.float32)
    if kind == "fixed":
        from jsrt_bone_index import lungs_only
        m = lungs_only(img8)
        if m is None:
            return None
        return cv2.GaussianBlur(m.astype(np.uint8) * 255, (31, 31), 0).astype(np.float32) / 255.0
    raise ValueError(kind)


def blend_channel(img8, net_out, mask, blend=0.7):
    """Cùng công thức với suppress_image_masked. mask None -> giữ nguyên ảnh gốc."""
    if mask is None:
        return img8.copy()
    img = img8.astype(np.float32) / 255.0
    inside = blend * np.clip(net_out, 0, 1) + (1 - blend) * img
    return (np.clip(mask * inside + (1 - mask) * img, 0, 1) * 255).astype(np.uint8)


def channel(net, img8, device, size, kind, blend=0.7):
    from src.bone_suppression import suppress_image
    out = suppress_image(net, img8.astype(np.float32) / 255.0, device, size)
    return blend_channel(img8, out, make_mask(img8, kind), blend)


def main(a):
    import torch
    from src.bone_suppression import load_bs_model, suppress_image
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    net, size = load_bs_model(a.bs_ckpt, dev)
    files = sorted(glob.glob(os.path.join(a.images, "*.png")))
    if len(files) != 247:
        raise SystemExit(f"CONG HONG: {len(files)} anh, can 247")
    for k in KINDS:
        os.makedirs(f"{a.out_root}_{k}", exist_ok=False)     # không trộn với lần chạy cũ
    worst, diff, none = 0, 0, []
    for f in files:
        name = os.path.basename(f)
        im = cv2.imread(f, cv2.IMREAD_GRAYSCALE)
        out = suppress_image(net, im.astype(np.float32) / 255.0, dev, size)
        ch = {}
        for k in KINDS:
            m = make_mask(im, k)
            if m is None:
                none.append(name)
            ch[k] = blend_channel(im, out, m)
            cv2.imwrite(os.path.join(f"{a.out_root}_{k}", name), ch[k])
        pub = cv2.imread(os.path.join(a.published, name), cv2.IMREAD_GRAYSCALE)
        worst = max(worst, int(np.abs(ch["old"].astype(int) - pub).max()))
        diff += int((ch["old"] != ch["fixed"]).any())
    rep = {"n": len(files), "old_vs_published_max": worst,
           "n_old_differs_from_fixed": diff, "fixed_failed": none}
    print(json.dumps(rep))
    if worst > 3 or none or diff == 0:
        raise SystemExit("CONG HONG: kenh old khong tai lap kenh R1, hoac mat na moi khong dung duoc")
    json.dump(rep, open(f"{a.out_root}_ok.json", "w"))         # chỉ ghi khi mọi cổng đạt


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--images", default="data/jsrt/processed/images")
    p.add_argument("--published", default="data/jsrt/processed/images_bs")
    p.add_argument("--out-root", default="data/jsrt/processed/mk")
    p.add_argument("--bs-ckpt", default="checkpoints/bone_suppression_unet.pt")
    main(p.parse_args())
```

- [ ] **Step 4: Tạo `mask_effect.py`**

```python
"""mask_effect.py — so các kiểu mặt nạ, bootstrap hai tầng (hạt giống và ảnh). CPU.

    python mask_effect.py --prefix mk --seeds 10 --out runs/mask_effect_jsrt.json
    python mask_effect.py --prefix mkext --seeds 5 --coverage runs/r1_errata_coverage.json \
                          --out runs/mask_effect_vindr.json
"""
import argparse
import json

import numpy as np

from bootstrap_ci import evaluate, load_scores

ARMS = ("plain", "old", "fixed", "full")
CONTRASTS = (("fixed", "plain"), ("fixed", "old"), ("full", "plain"), ("old", "plain"))
RATES = [0.125, 0.25, 0.5, 1.0, 2.0, 4.0]


def cpm(packed, ix):
    return 100 * evaluate(packed, ix, RATES, [])["cpm"]


def verdict(ci):
    return "duong" if ci[0] > 0 else "am" if ci[1] < 0 else "chua phan biet duoc voi 0"


def contrast_table(runs, B, seed=0):
    """runs[arm] = list theo hạt giống, mỗi phần tử là packed cùng thứ tự ảnh."""
    S, n = len(runs["plain"]), len(runs["plain"][0])
    rng = np.random.default_rng(seed)
    score = lambda ix: {a: np.array([cpm(p, ix) for p in runs[a]]) for a in runs}
    full = score(np.arange(n))
    draws = {c: ([], []) for c in CONTRASTS}
    for _ in range(B):
        v, ss = score(rng.integers(0, n, n)), rng.integers(0, S, S)
        for c in CONTRASTS:
            d = v[c[0]] - v[c[1]]
            draws[c][0].append(d.mean())
            draws[c][1].append(d[ss].mean())
    out = {"n_images": n, "n_seeds": S, "B": B,
           "arms": {a: {"mean": float(x.mean()), "sd": float(x.std(ddof=1)),
                        "per_seed": x.tolist()} for a, x in full.items()}, "contrasts": {}}
    for c in CONTRASTS:
        d = full[c[0]] - full[c[1]]
        q = [[float(x) for x in np.percentile(z, [2.5, 97.5])] for z in draws[c]]
        out["contrasts"][f"{c[0]}-{c[1]}"] = {
            "delta": float(d.mean()), "sd_seed": float(d.std(ddof=1)),
            "n_positive": int((d > 0).sum()), "ci_image": q[0], "ci_two_level": q[1],
            "verdict": verdict(q[1])}
    return out


def load(prefix, seeds, keep=None):
    D = {a: [load_scores(f"runs/scores_{prefix}_{a}_s{s}.json") for s in range(seeds)]
         for a in ARMS}
    ids = sorted(D["plain"][0]["ids"])
    for a in ARMS:
        for d in D[a]:
            if sorted(d["ids"]) != ids:
                raise SystemExit(f"CONG HONG: tap anh cua {a} khac nhanh plain")
    ids = [i for i in ids if keep is None or i in keep]
    return {a: [[dict(zip(d["ids"], d["packed"]))[i] for i in ids] for d in D[a]] for a in ARMS}


def main(a):
    res = {"all": contrast_table(load(a.prefix, a.seeds), a.B)}
    if a.coverage:
        cov = json.load(open(a.coverage))["vindr"]
        keep = {i for i, v in cov.items() if v}          # ảnh lungs_only tách được phổi
        res["mask_available"] = contrast_table(load(a.prefix, a.seeds, keep), a.B)
    json.dump(res, open(a.out, "w"), indent=2)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--prefix", required=True)
    p.add_argument("--seeds", type=int, required=True)
    p.add_argument("--coverage")
    p.add_argument("--B", type=int, default=10000)
    p.add_argument("--out", required=True)
    main(p.parse_args())
```

- [ ] **Step 5: Chạy test**

Run: `rtk proxy python3 -m pytest -q tests`
Expected: PASS, 34 test (28 cũ và 6 mới)

- [ ] **Step 6: Commit**

```bash
git add bs_mask.py mask_effect.py tests/test_bs_mask.py
git commit -m "Ba kieu mat na cho kenh khu xuong va bang so sanh hai tang

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

### Task 2: Gieo hạt cho head ngoài, cờ mặt nạ, script chạy (CPU)

Head ngoài của R1 không gieo hạt giống, nên hai nhánh lệch cả ở khởi tạo. Bản `raddino_export_head.py` trong repo cũng thiếu `--feat-dir` và `--out` mà máy chủ đã dùng, nên người ngoài chưa tái lập được đối chứng ngoài của R1.

**Files:**
- Modify: `raddino_export_head.py`, `external_vindr.py`
- Create: `maskrun.sh`

**Interfaces:**
- Consumes: `bs_mask.channel` từ Task 1.
- Produces: `raddino_export_head.py --feat-dir DIR --out FILE --seed N`; `external_vindr.py --bs-mask old|fixed|full`; `maskrun.sh smoke|features|jsrt|external`.

- [ ] **Step 1: `raddino_export_head.py`**

Sau `cfg = yaml.safe_load(open(a.config))` thêm:

```python
    if a.seed is not None:
        np.random.seed(a.seed)
        torch.manual_seed(a.seed)
    FEAT = a.feat_dir or FEAT_DIR
```

Thay ba chỗ `os.path.join(FEAT_DIR, ...)` trong `main` bằng `os.path.join(FEAT, ...)` (dòng nạp `coords.json`, dòng lọc `stems`, dòng `probe`) và chỗ thứ tư trong vòng huấn luyện (`k + ".npy"`). Thay `out = "checkpoints/raddino_head.pt"` bằng:

```python
    out = a.out or "checkpoints/raddino_head.pt"
```

Thêm trước `main(p.parse_args())`:

```python
    p.add_argument("--feat-dir", default=None,
                   help="thu muc dac trung; mac dinh features_aug")
    p.add_argument("--out", default=None, help="duong dan checkpoint head")
    p.add_argument("--seed", type=int, default=None,
                   help="gieo hat giong; bo trong thi nhu R1, khong gieo")
```

- [ ] **Step 2: `external_vindr.py`**

Thay `bs = gen_bone_suppressed(u8, bs_model, device, size, a.blend)` bằng:

```python
        if bs_model is None or a.bs_mask == "old":
            bs = gen_bone_suppressed(u8, bs_model, device, size, a.blend)
        else:
            from bs_mask import channel
            bs = channel(bs_model["net"], u8, device, bs_model["in_size"], a.bs_mask, a.blend)
```

Thêm cạnh `--blend`:

```python
    p.add_argument("--bs-mask", choices=["old", "fixed", "full"], default="old",
                   help="mặt nạ khi trộn kênh khử xương; old = như R1")
```

Trong dict ghi `runs/results_*.json`, sau `"bone_suppression": bs_model is not None,` thêm `"bs_mask": a.bs_mask if bs_model else None,`.

- [ ] **Step 3: Tạo `maskrun.sh`**

```bash
#!/bin/bash
# maskrun.sh — đo mức tăng nhờ khử xương với mặt nạ phổi đúng.
#   bash maskrun.sh smoke | features | jsrt | external
# Chạy lại cùng lệnh là tiếp tục: lần nào có runs/scores_<tag>.json thì bỏ qua.
# Mọi tag bắt đầu bằng mk, không ghi đè file nào của R1.
set -uo pipefail
source ~/miniconda3/etc/profile.d/conda.sh
conda activate ai
cd ~/workspace/cancer-detection/cxr_nodule || exit 1
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONUNBUFFERED=1
mkdir -p logs runs checkpoints/mk
CFG=configs/jsrt_10fold.yaml
ARMS="plain old fixed full"

die() { echo "### HONG: $*"; exit 1; }

gpu_free() {
  python -c "import torch,sys; f=torch.cuda.mem_get_info()[0]/2**20; print(f'### GPU trong {f:.0f} MiB'); sys.exit(f<4500)" \
    || die "GPU dang bi chuong trinh khac giu, can it nhat 4500 MiB"
}

step() {   # step <tag> <file phai sinh ra> <lenh...>
  local T=$1 F=$2; shift 2
  [ -s "$F" ] && { echo "### $T da co"; return 0; }
  echo "### $T $(date +%H:%M:%S)"
  echo "$(date -Is) $T :: $*" >> runs/mk_manifest.txt
  "$@" > "logs/$T.log" 2>&1 || { tail -20 "logs/$T.log"; die "$T"; }
  [ -s "$F" ] || die "$T khong sinh ra $F"
}

features() {
  step mk_channels data/jsrt/processed/mk_ok.json python bs_mask.py
  for a in $ARMS; do
    d=data/jsrt/processed/mk_$a
    if [ "$a" = plain ]; then d=/khong-ton-tai
    else [ "$(ls $d | wc -l)" = 247 ] || die "$d khong du 247 anh"; fi
    step mk_feat_$a features_mk_$a/coords.json \
      python raddino_extract2.py --config $CFG --variants 1 --bs-dir $d --out-dir features_mk_$a
  done
  python - <<'P' || die "dac trung khong hop le"
import glob, json, numpy as np
A = ("plain", "old", "fixed", "full")
M = {a: json.load(open(f"features_mk_{a}/coords.json")) for a in A}
for a in A:
    assert len(glob.glob(f"features_mk_{a}/*_v0.npy")) == 247, a
    assert M[a]["use_bs"] == (a != "plain"), a
    assert json.dumps(M[a]["coords"]) == json.dumps(M["plain"]["coords"]), a
F = {a: np.load(f"features_mk_{a}/JPCLN038_v0.npy") for a in A}
for i, a in enumerate(A):
    for b in A[i + 1:]:
        assert np.abs(F[a] - F[b]).max() > 0, (a, b)
print("### CONG DAC TRUNG DAT")
P
}

jsrt() {
  for s in 0 1 2 3 4 5 6 7 8 9; do for a in $ARMS; do
    step mk_${a}_s$s runs/scores_mk_${a}_s$s.json \
      python raddino_train3.py --config $CFG --epochs 60 --seed $s --max-variants 1 \
        --feat-dir features_mk_$a --tag mk_${a}_s$s
  done; done
}

external() {
  for s in 0 1 2 3 4; do for a in $ARMS; do
    h=checkpoints/mk/head_${a}_s$s.pt
    step mkhead_${a}_s$s $h \
      python raddino_export_head.py --config $CFG --feat-dir features_mk_$a --seed $s --out $h
    if [ "$a" = plain ]; then opt=(--bs-ckpt ""); else opt=(--bs-mask $a); fi
    step mkext_${a}_s$s runs/scores_mkext_${a}_s$s.json \
      python external_vindr.py --head $h --margin 21 --tag mkext_${a}_s$s "${opt[@]}"
  done; done
}

smoke() {
  step mk_smoke runs/scores_mk_smoke.json \
    python raddino_train3.py --config $CFG --epochs 2 --seed 0 --max-variants 1 \
      --feat-dir features_mk_fixed --tag mk_smoke
  h=checkpoints/mk/head_smoke.pt
  step mkhead_smoke $h python raddino_export_head.py --config $CFG --epochs 2 --seed 0 \
      --feat-dir features_mk_fixed --out $h
  step mkext_smoke runs/scores_mkext_smoke.json \
    python external_vindr.py --head $h --bs-mask fixed --margin 21 --limit 20 --tag mkext_smoke
}

case "${1:-}" in smoke|features|jsrt|external) ;; *) die "dung: maskrun.sh smoke|features|jsrt|external" ;; esac
gpu_free
"$1"
echo "### HET $1 $(date)"
```

- [ ] **Step 4: Kiểm cú pháp và cờ**

```bash
bash -n maskrun.sh
python3 raddino_export_head.py --help | grep -E "feat-dir|out|seed"
python3 external_vindr.py --help | grep bs-mask
rtk proxy python3 -m pytest -q tests
```

Expected: không lỗi cú pháp, đủ bốn cờ, 34 test đạt. Nếu máy này thiếu torch thì chạy hai lệnh `--help` trên máy chủ ở Task 3.

- [ ] **Step 5: Commit**

```bash
git add raddino_export_head.py external_vindr.py maskrun.sh
git commit -m "Gieo hat cho head ngoai, co --bs-mask va script chay maskrun.sh

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

### Task 3: Chép mã và chạy thử (GPU, CẦN TÁC GIẢ ĐỒNG Ý)

- [ ] **Step 1: Tác giả chuẩn bị máy**

GPU phải trống ít nhất 4.500 MiB. Ngày 26/12 ứng dụng `app.py` (môi trường `eva-nlp`, cổng 7860) đang giữ khoảng 4,5 GB. **Tác giả tự tắt nó.** Tạm hoãn Windows Update và tắt chế độ ngủ.

- [ ] **Step 2: Sao lưu rồi chép mã**

```bash
~/.cxr/rs 'cp -n raddino_export_head.py raddino_export_head.py.premk; cp -n external_vindr.py external_vindr.py.premk; ls *.premk'
for f in bs_mask.py jsrt_bone_index.py raddino_export_head.py external_vindr.py maskrun.sh; do ~/.cxr/rs "cat > $f" < $f; sleep 5; done
~/.cxr/rs 'md5sum bs_mask.py jsrt_bone_index.py raddino_export_head.py external_vindr.py maskrun.sh'
md5 -q bs_mask.py jsrt_bone_index.py raddino_export_head.py external_vindr.py maskrun.sh
```

Expected: hai danh sách md5 trùng nhau.

- [ ] **Step 3: Sinh kênh và đặc trưng**

Run: `~/.cxr/rs 'bash maskrun.sh features'`
Expected: `old_vs_published_max` không quá 3, `fixed_failed` rỗng, `### CONG DAC TRUNG DAT`, `### HET features`.
Nếu bị ngắt giữa lúc sinh kênh: xoá ba thư mục `mk_old`, `mk_fixed`, `mk_full` trong `data/jsrt/processed/` rồi chạy lại. Nếu bị ngắt lúc trích đặc trưng: chỉ xoá `features_mk_<nhánh>` đang dở.

- [ ] **Step 4: Chạy thử 2 epoch**

Run: `~/.cxr/rs 'bash maskrun.sh smoke'`
Expected: `### HET smoke`, không tràn bộ nhớ. Con số của lần này không có ý nghĩa.

### Task 4: Chạy đủ (GPU, khoảng một đêm)

- [ ] **Step 1: Phóng**

```bash
~/.cxr/rs 'nohup setsid bash -c "bash maskrun.sh jsrt && bash maskrun.sh external" > maskrun_main.log 2>&1 < /dev/null & sleep 2; tail -3 maskrun_main.log'
```

- [ ] **Step 2: Theo dõi, không can thiệp**

Run: `~/.cxr/rs 'tail -3 maskrun_main.log; ls runs/scores_mk_*_s*.json runs/scores_mkext_*_s*.json 2>/dev/null | wc -l'`
Expected cuối cùng: `### HET external` và 60 file (40 JSRT, 20 VinDr). **Không sửa `maskrun.sh` khi nó đang chạy.**
Không xem hiệu số giữa chừng để quyết định dừng hay thêm.

- [ ] **Step 3: Lấy kết quả về**

```bash
~/.cxr/rs 'tar czf - runs/scores_mk_*_s*.json runs/scores_mkext_*_s*.json runs/mk_manifest.txt | base64' | base64 -d | tar xzf -
ls runs/scores_mk_*_s*.json | wc -l; ls runs/scores_mkext_*_s*.json | wc -l
```

Expected: 40 và 20.

### Task 5: Phân tích và cập nhật bài (CPU)

- [ ] **Step 1: Tính**

```bash
python3 mask_effect.py --prefix mk --seeds 10 --out runs/mask_effect_jsrt.json
python3 mask_effect.py --prefix mkext --seeds 5 --coverage runs/r1_errata_coverage.json --out runs/mask_effect_vindr.json
```

Mỗi lệnh mất vài phút tới khoảng 20 phút. Expected: `n_images` là 247; ở VinDr là 1.426 trong `all` và 1.142 trong `mask_available`.

- [ ] **Step 2: Kiểm mốc trước khi đọc kết quả chính**

Trung bình `old` và `plain` phải cách bản R1 (43,3 và 40,4) không quá 2,5 điểm. Nếu vượt: dừng, tìm nguyên nhân, chưa đọc `fixed` − `plain`.

- [ ] **Step 3: Áp quy tắc quyết định** đúng bảng ở phần thiết kế, trên `contrasts["fixed-plain"]["ci_two_level"]` của `all` (JSRT) và `mask_available` (VinDr).

- [ ] **Step 4: Viết báo cáo** `docs/superpowers/specs/2026-12-27-ket-qua-mat-na-phoi.md`: đủ bốn nhánh, đủ bốn hiệu số, cả khoảng theo ảnh lẫn hai tầng.

- [ ] **Step 5: Soạn câu sửa** cho `paper/main.tex`, `paper/main_vi.tex` và `paper/r1_correction/`, đưa tác giả đọc trước khi áp nếu tiêu đề hoặc tóm tắt phải đổi.

- [ ] **Step 6: Commit** mã, file điểm (`runs/scores_mk*.json` nếu tổng dưới 50 MB), hai file `mask_effect_*.json` và báo cáo. Không push.
