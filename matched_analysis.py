"""
matched_analysis.py -- the bone-suppression contrast with a MATCHED detection head.

The initial RAD-DINO contrast compared two training scripts: the 3-channel arm came
from raddino_train2.py (no dropout in the detection head) and the bone-suppressed arm
from raddino_train3.py (2-D dropout 0.1). The ctl_* runs train both arms with
raddino_train3.py, with and without dropout. This script computes every number the
paper quotes from them, and writes runs/matched_analysis.json. CPU only.

Same rules as bootstrap_ci.py: resample IMAGES, recompute the FROC threshold inside
every resample, apply the same image indices to every run. The weighted evaluation
below is an exact re-expression of bootstrap_ci.evaluate; --check proves it.

    python matched_analysis.py [--seeds 16] [--check]
"""
import os, json, glob, argparse
import numpy as np
from bootstrap_ci import load_scores, evaluate

RATES = [0.125, 0.25, 0.5, 1.0, 2.0, 4.0]
KEYS = ["cpm"] + [f"sub{s}@1.0" for s in range(1, 6)]
RULES = ["fixed15", "fixed7p5", "radius0", "radius5", "radius10"]
TOP = 6000


class Run:
    def __init__(self, path, keep=None):
        d = load_scores(path)
        order = [i for i in np.argsort(d["ids"]) if keep is None or d["ids"][i] in keep]
        P = [d["packed"][i] for i in order]
        self.ids = [d["ids"][i] for i in order]
        self.n = len(P)
        self.img = np.concatenate([[i] * len(p[0]) for i, p in enumerate(P)]).astype(int)
        self.sc = np.concatenate([p[0] for p in P])
        self.sb = np.concatenate([p[1] for p in P])
        fp = np.concatenate([p[2] for p in P])
        fi = np.concatenate([[i] * len(p[2]) for i, p in enumerate(P)]).astype(int)
        o = np.argsort(-fp, kind="stable")[:TOP]
        self.fp, self.fi = fp[o], fi[o]

    def metrics(self, W, full=False):
        """W: (B, n) image counts. Returns (B, 6): CPM and levels 1-5 at 1.0 FP/image."""
        B, n = W.shape
        cum = np.cumsum(W[:, self.fi], axis=1)
        w = W[:, self.img].astype(float)
        sens, lev = np.zeros((B, len(RATES))), np.full((B, 5), np.nan)
        for j, f in enumerate(RATES):
            k = int(round(n * f))
            assert (cum[:, -1] >= k).all(), "TOP too small"
            thr = self.fp[(cum >= k).argmax(1)]
            hit = (self.sc[None] >= thr[:, None]) & (self.sc > 0)[None]
            sens[:, j] = (w * hit).sum(1) / w.sum(1)
            if f == 1.0:
                for s in range(5):
                    m = self.sb == s + 1
                    den = w[:, m].sum(1)
                    lev[:, s] = np.divide((w * hit)[:, m].sum(1), den,
                                          out=np.full(B, np.nan), where=den > 0)
        if full:                                  # every operating point, then the levels
            return 100 * np.column_stack([sens, lev])
        return 100 * np.column_stack([sens.mean(1), lev])


def weights(B, n, seed):
    rng = np.random.RandomState(seed)
    return np.stack([np.bincount(rng.randint(0, n, n), minlength=n) for _ in range(B)])


def table(paths, W, full, keep=None):
    runs = [Run(p, keep) for p in paths]
    assert all(r.ids == runs[0].ids for r in runs)
    return (np.stack([r.metrics(full)[0] for r in runs]),
            np.stack([r.metrics(W) for r in runs]))


def ci(x):
    return [float(v) for v in np.nanpercentile(x, [2.5, 97.5])]


def pval(x):
    x = x[np.isfinite(x)]
    return float(max(min(1, 2 * min((x <= 0).mean(), (x >= 0).mean())), 1 / (len(x) + 1)))


def bh(p):
    p = np.asarray(p); o = np.argsort(p); m = len(p)
    q = np.minimum.accumulate((p[o] * m / np.arange(1, m + 1))[::-1])[::-1]
    r = np.empty(m); r[o] = np.minimum(q, 1); return [float(v) for v in r]


def contrast(A, B, rs=0, ids=None):
    """A, B = (points (S,6), boot (S,B,6)); difference B - A paired by seed and image."""
    dp, db = B[0] - A[0], B[1] - A[1]
    S, nb, _ = db.shape
    m = db.mean(0)
    rng = np.random.RandomState(1000 + rs)
    si = rng.randint(0, S, (nb, S))
    two = np.stack([db[si[b], b].mean(0) for b in range(nb)])
    so = dp[rng.randint(0, S, (nb, S))].mean(1)
    a, b = A[0][:, 0], B[0][:, 0]
    sd = lambda x: float(np.std(x, ddof=1)) if S > 1 else None
    out = {"n_seeds": S, "a": a.tolist(), "b": b.tolist(), "d": dp[:, 0].tolist(),
           "a_mean": float(a.mean()), "a_sd": sd(a), "b_mean": float(b.mean()), "b_sd": sd(b),
           "d_mean": float(dp[:, 0].mean()), "d_sd": sd(dp[:, 0]),
           "positive": int((dp[:, 0] > 0).sum()),
           "r": float(np.corrcoef(a, b)[0, 1]) if S > 2 else None}
    for k, key in enumerate(KEYS):
        w1, w2 = ci(m[:, k]), ci(two[:, k])
        out[key] = {"d": float(dp[:, k].mean()), "image": w1, "p": pval(m[:, k]),
                    "two": w2, "p_two": pval(two[:, k]), "seeds_only": ci(so[:, k]),
                    "widening": (w2[1] - w2[0]) / (w1[1] - w1[0]) if w1[1] > w1[0] else None,
                    "per_seed": dp[:, k].tolist(),
                    "a": float(A[0][:, k].mean()), "b": float(B[0][:, k].mean())}
    for v, q in zip(KEYS[1:], bh([out[k]["p"] for k in KEYS[1:]])):
        out[v]["q"] = q
    best = np.nanargmax(dp[:, 1:], axis=1) + 1
    out["largest_gain_level"] = [int(x) for x in best]
    sig = [[int(pval(db[s, :, k]) < 0.05) * int(np.sign(dp[s, k])) for k in range(6)] for s in range(S)]
    out["single_run_nominal"] = sig
    return out


def main(a):
    f = lambda t, ss: [f"{a.runs}/scores_{t}{s}.json" for s in ss]
    n = 247
    W, full = weights(a.B, n, a.seed), np.ones((1, n), int)
    if a.check:
        p = f("ctl_bone_d10_s", [0])[0]; d = load_scores(p); r = Run(p)
        o = np.argsort(d["ids"]); P = [d["packed"][i] for i in o]
        M = r.metrics(W[:200]); worst = 0
        for b in range(200):
            e = evaluate(P, np.repeat(np.arange(n), W[b]), RATES, [1, 2, 3, 4, 5])
            worst = max(worst, np.nanmax(np.abs(M[b] - [100 * e[k] for k in KEYS])))
        print("max |weighted - evaluate| over 200 resamples:", worst); assert worst < 1e-9
    T = lambda t, ss: table(f(t, ss), W, full)
    S5, SN = range(5), range(a.seeds)
    pd, bd, p0, b0 = T("ctl_plain_d10_s", SN), T("ctl_bone_d10_s", SN), T("ctl_plain_d0_s", S5), T("ctl_bone_d0_s", S5)
    five = lambda t: (t[0][:5], t[1][:5])
    ip, ib = T("plain_s", S5), T("unet_s", S5)
    R = {"B": a.B, "resampling_seed": a.seed,
         "matched": contrast(pd, bd), "matched5": contrast(five(pd), five(bd)),
         "nodrop5": contrast(p0, b0), "dropout_plain5": contrast(p0, five(pd)),
         "dropout_bone5": contrast(b0, five(bd)), "initial": contrast(ip, ib),
         "initial_plain_vs_nodrop": contrast(ip, p0),
         "interaction5": contrast((b0[0] - p0[0], b0[1] - p0[1]),
                                  (five(bd)[0] - five(pd)[0], five(bd)[1] - five(pd)[1]))}
    R["two_level_repeats"] = [contrast(pd, bd, rs)["cpm"]["two"] for rs in (1, 2, 3)]
    R["unseen_vs_matched5"] = contrast(five(pd), T("unet_chuathay_s", S5))
    R["seen_vs_matched5"] = contrast(five(pd), T("unet_thay_s", S5))
    if os.path.exists(f"{a.runs}/scores_ctl_loocv_bone.json"):
        L = T("ctl_loocv_plain", [""]), T("ctl_loocv_bone", [""])
        R["loocv"] = contrast(*L)
        for k, t in zip(("plain", "bone"), L): R["loocv"][k + "_ci"] = ci(t[1][0, :, 0])
        g = (bd[1] - pd[1]).mean(0) - (L[1][1] - L[0][1])[0]
        g0 = (bd[0] - pd[0]).mean(0) - (L[1][0] - L[0][0])[0]
        R["protocol_gap"] = {k: {"d": float(g0[i]), "ci": ci(g[:, i]), "p": pval(g[:, i])} for i, k in enumerate(KEYS)}
    cov = json.load(open("runs/r1_errata_coverage.json"))["jsrt"]   # images where the mask kept both lungs
    keep = {i for i, v in cov.items() if min(v) >= 0.5}
    Wk, fk = weights(a.B, len(keep), a.seed), np.ones((1, len(keep)), int)
    R["matched_nolost"] = contrast(table(f("ctl_plain_d10_s", SN), Wk, fk, keep), table(f("ctl_bone_d10_s", SN), Wk, fk, keep))
    R["matched_nolost"]["n_images"] = len(keep)
    if a.tol:
        for r in RULES:
            A = table([f"{a.tol}/plain_s{s}_{r}.json" for s in SN], W, full)
            B = table([f"{a.tol}/bone_s{s}_{r}.json" for s in SN], W, full)
            R["tol_" + r] = contrast(A, B)
    json.dump(R, open(a.out, "w"), indent=1)
    for k, v in R.items():
        if isinstance(v, dict) and "cpm" in v and "a_mean" in v:
            c = v["cpm"]; print(f"{k:<26} S={v['n_seeds']:<3} {v['a_mean']:.1f} -> {v['b_mean']:.1f}  {c['d']:+.1f} "
                  f"image [{c['image'][0]:+.1f}, {c['image'][1]:+.1f}] p={c['p']:.3f}  two [{c['two'][0]:+.1f}, {c['two'][1]:+.1f}]  +{v['positive']}/{v['n_seeds']}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--runs", default="runs"); p.add_argument("--seeds", type=int, default=16)
    p.add_argument("--B", type=int, default=5000); p.add_argument("--seed", type=int, default=0)
    p.add_argument("--tol", help="directory of files re-matched by jsrt_tolerance.py")
    p.add_argument("--check", action="store_true")
    p.add_argument("--out", default="runs/matched_analysis.json")
    main(p.parse_args())
