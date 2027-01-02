"""vcv_analysis.py -- phan tich chot truoc cua thi nghiem xac nhan tren VinDr (docs/protocol_diagnostic.md, Sua doi 4). CPU.
    python vcv_analysis.py           # can runs/scores_vcv{m14,m0,m21,v2m14}_{plain,qure}_s0..15.json
    python vcv_analysis.py --check   # kiem ma tren diem da co cua phep kiem ngoai, khong dung diem moi
Dung Run/weights/contrast/bh cua matched_analysis.py; chi doi TOP va chia nho bootstrap cho vua bo nho.
"""
import sys, json, numpy as np
from concurrent.futures import ProcessPoolExecutor
import matched_analysis as M
M.TOP = 20000; B, N, SN = 5000, 1426, range(16); L = ['cpm', 'sub1@1.0', 'sub2@1.0', 'sub3@1.0']
def run(p, B=B):
    r = M.Run(p); assert r.n == N, (p, r.n); W = M.weights(B, N, 0)
    return r.ids, r.metrics(np.ones((1, N), int))[0], np.concatenate([r.metrics(W[i:i + 250]) for i in range(0, B, 250)])
def tab(ex, paths):
    R = list(ex.map(run, paths)); assert all(x[0] == R[0][0] for x in R); return R[0][0], np.stack([x[1] for x in R]), np.stack([x[2] for x in R])
def cmp(ex, a, b, lev=True):
    i, A0, A1 = tab(ex, a); j, B0, B1 = tab(ex, b); assert i == j
    for x in (A0, A1, B0, B1): x[..., 4 if lev else 1:] = 0          # khong co muc 4, 5: bac si danh dau chi 1-3
    c = M.contrast((A0, A1), (B0, B1)); c.pop('largest_gain_level'); c.pop('single_run_nominal'); c = {k: v for k, v in c.items() if not k.startswith(('sub4', 'sub5'))}
    for k, q in zip(L[1:], M.bh([c[k]['p_two'] for k in L[1:]])): c[k]['q'] = q
    return c
def show(n, c):
    x = c['cpm']; sd = lambda v: 0 if v is None else v
    print(f"{n:<22}{c['a_mean']:.2f} ± {sd(c['a_sd']):.2f} -> {c['b_mean']:.2f} ± {sd(c['b_sd']):.2f}  {x['d']:+.2f} hai tang [{x['two'][0]:+.2f}, {x['two'][1]:+.2f}] p={x['p_two']:.4f}  anh [{x['image'][0]:+.2f}, {x['image'][1]:+.2f}]  duong {c['positive']}/{c['n_seeds']}")
if __name__ == '__main__':
    with ProcessPoolExecutor(6) as ex:
        if '--check' in sys.argv:
            show('kiem: ngoai, 14 px', cmp(ex, ['runs/scores_plain_m14.json'], ['runs/scores_vindr_m14.json'], lev=False)); sys.exit()
        R = {'B': B}
        for lab in ('m14', 'm0', 'm21', 'v2m14'):
            f = lambda t: [f'runs/scores_vcv{lab}_{t}_s{s}.json' for s in SN]; R[lab] = cmp(ex, f('plain'), f('qure')); show(('CHINH ' if lab == 'm14' else 'phu ') + lab, R[lab])
        for k in L[1:]: v = R['m14'][k]; print(f"  {k[3]} bac si @1 FP: {v['a']:.1f} -> {v['b']:.1f}  {v['d']:+.1f} [{v['two'][0]:+.1f}, {v['two'][1]:+.1f}] p={v['p_two']:.3f} q={v['q']:.3f}")
        lo, hi = R['m14']['cpm']['two']; R['ket_luan'] = 'CO ICH' if lo > 0 else 'CO HAI' if hi < 0 else 'CHUA CHUNG MINH DUOC'; print('KET LUAN THEO QUY TAC CHOT TRUOC:', R['ket_luan'])
    json.dump(R, open('runs/vcv_analysis.json', 'w'), indent=1)
