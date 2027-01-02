"""diag_analysis.py -- phan tich chot truoc cho kenh khu xuong day du va Buoc 1.
Dung nguyen Run/contrast/weights cua matched_analysis.py. CPU.
    python diag_analysis.py full     # docs/protocol_full_suppression.md
    python diag_analysis.py qure     # docs/protocol_diagnostic.md, Sua doi 3 (tham do)
    python diag_analysis.py step1    # docs/protocol_diagnostic.md, Buoc 1
"""
import sys, json, numpy as np
from matched_analysis import table, weights, contrast, KEYS
mode = sys.argv[1]; n, B, SN = 247, 5000, range(16)
f = lambda t: [f"runs/scores_ctl_{t}_d10_s{s}.json" for s in SN]
def T(t, keep=None):
    k = n if keep is None else len(keep); return table(f(t), weights(B, k, 0), np.ones((1, k), int), keep)
def show(name, c):
    x = c["cpm"]; print(f"{name:<34}{c['a_mean']:.1f} ± {c['a_sd']:.1f} -> {c['b_mean']:.1f} ± {c['b_sd']:.1f}  {x['d']:+.2f} hai tang [{x['two'][0]:+.2f}, {x['two'][1]:+.2f}] p={x['p_two']:.3f}"
        f"  anh [{x['image'][0]:+.2f}, {x['image'][1]:+.2f}]  duong {c['positive']}/16  sd hieu {c['d_sd']:.1f}")
R = {"B": B}
if mode == "full":
    P, O, F = T("plain"), T("bone"), T("full")
    R["main"] = contrast(P, F); R["vs_old"] = contrast(O, F)
    show("CHINH: 3 kenh -> khu day du", R["main"]); show("kenh cu -> khu day du", R["vs_old"])
    for k in KEYS[1:]: v = R["main"][k]; print("  ", k, f"{v['d']:+.1f} [{v['two'][0]:+.1f}, {v['two'][1]:+.1f}] q={v['q']:.3f}")
elif mode == "qure":
    P, O, F, Q = T("plain"), T("bone"), T("full"), T("qure")
    R["main"], R["vs_full"], R["vs_old"] = contrast(P, Q), contrast(F, Q), contrast(O, Q)
    show("CHINH: 3 kenh -> Qure", R["main"]); show("U-Net manh -> Qure", R["vs_full"]); show("kenh trong bai -> Qure", R["vs_old"])
    for k in KEYS[1:]: v = R["main"][k]; print("  ", k, f"{v['d']:+.1f} [{v['two'][0]:+.1f}, {v['two'][1]:+.1f}] p_anh={v['p']:.3f} q_anh={v['q']:.3f}")
    ps = sorted([(contrast(P, O)["cpm"]["p_two"], "bai"), (contrast(P, F)["cpm"]["p_two"], "unet_manh"), (R["main"]["cpm"]["p_two"], "qure")])
    h, m = {}, 0
    for i, (p, k) in enumerate(ps): m = max(m, min(1, (3 - i) * p)); h[k] = m
    R["holm3"] = h; R["p_goc"] = {k: p for p, k in ps}; print("p goc", R["p_goc"], "| Holm 3 kenh", h)
else:
    from bootstrap_ci import load_scores; non = set(json.load(open("runs/diag_step1_nopair.json"))["no_pair"])
    ids = set(load_scores(f("plain")[0])["ids"])
    pairs = {"O2": ("plain", "o2"), "O3": ("o3c", "o3"), "O1": ("plain", "o1"), "O3c": ("plain", "o3c")}
    for k, (a, b) in pairs.items(): R[k] = contrast(T(a), T(b)); show(f"{k}: {a} -> {b}", R[k])
    ps = sorted((R[k]["cpm"]["p_two"], k) for k in ("O2", "O3"))
    h1 = min(1, 2 * ps[0][0]); h = {ps[0][1]: h1, ps[1][1]: min(1, max(h1, ps[1][0]))}; R["holm"] = h
    R["gate"] = [k for k in ("O2", "O3") if h[k] < .05 and R[k]["cpm"]["d"] > 0]; print("Holm", h, "| QUA CONG:", R["gate"] or "khong")
    if True:
        keep = {i for i in ids if i not in non}; assert len(keep) == 241
        for k, (a, b) in pairs.items(): R[k + "_241"] = contrast(T(a, keep), T(b, keep)); show(f"{k} tren 241 anh", R[k + "_241"])
json.dump(R, open(f"runs/diag_{mode}.json", "w"), indent=1)
