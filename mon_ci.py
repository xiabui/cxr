"""mon_ci.py -- khoang tin cay tam tinh cho trang giam sat. Mot nhan CPU, uu tien thap nhat, khong dung GPU.
    nice -n 19 python mon_ci.py <thu muc ghi>      # chay mai, tinh lai khi co them hat giong
    python mon_ci.py --kiem                        # doi chieu voi runs/diag_full.json va runs/diag_qure.json
Dung Run/weights/contrast cua matched_analysis.py (hai tang: hat giong va anh, B = 5000). Chi de xem giua chung: so lan
chay da chot, ket luan chi lay tu diag_analysis.py va vcv_analysis.py khi du 16 hat giong."""
import os, sys, json, time
os.environ.setdefault('OMP_NUM_THREADS', '1'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
import matched_analysis as M
B, SEEDS = 5000, range(16); C, WT = {}, {}
COMP = [('cxr-full', 'plain', 'full'), ('cxr-qure', 'plain', 'qure'), ('cxr-diag1', 'plain', 'o2'), ('cxr-diag1', 'o3c', 'o3'),
        ('cxr-diag1', 'plain', 'o1'), ('cxr-diag1', 'plain', 'o3c'), ('cxr-vcv', 'vplain', 'vqure')]
def path(a, s): return f'runs/scores_vcvm14_{a[1:]}_s{s}.json' if a[0] == 'v' else f'runs/scores_ctl_{a}_d10_s{s}.json'
def one(p):
    k = (p, os.path.getmtime(p))
    if k not in C:
        v = 'vcvm14' in p; M.TOP = 20000 if v else 6000; r = M.Run(p); n = 1426 if v else 247; assert r.n == n, (p, r.n)
        if n not in WT: WT[n] = M.weights(B, n, 0).astype(np.int16)
        C[k] = r.ids, r.metrics(np.ones((1, n), int))[0], np.concatenate([r.metrics(WT[n][i:i + 250]) for i in range(0, B, 250)])
    return C[k]
def ci(a, b, S):
    X, Y = [one(path(a, s)) for s in S], [one(path(b, s)) for s in S]; assert all(t[0] == X[0][0] for t in X + Y)
    st = lambda Z: tuple(np.stack([z[i] for z in Z]) for i in (1, 2))
    x, y = st(X), st(Y)
    for z in x + y: z[~np.isfinite(z)] = 0                       # muc do kho khong co not nao (VinDr chi co 1-3)
    return M.contrast(x, y)['cpm']
if '--kiem' in sys.argv:
    for m in ('full', 'qure'):
        t, r, o = time.time(), ci('plain', m, SEEDS), json.load(open(f'runs/diag_{m}.json'))['main']['cpm']
        e = max(abs(r['d'] - o['d']), abs(r['p_two'] - o['p_two']), *(abs(u - v) for u, v in zip(r['two'], o['two'])))
        print(m, [round(v, 2) for v in r['two']], 'lech lon nhat', e, f'{time.time() - t:.0f} s'); assert e < 1e-9
    sys.exit()
OUT = sys.argv[1] + '/ci.json'; done = {}
while True:
    for q, a, b in COMP:
        try:
            S = [s for s in SEEDS if os.path.exists(path(a, s)) and os.path.exists(path(b, s)) and min(time.time() - os.path.getmtime(path(z, s)) for z in (a, b)) > 5]
            if len(S) < 3 or done.get((q, a, b), {}).get('seeds') == S: continue
            r = ci(a, b, S); done[q, a, b] = dict(q=q, a=a, b=b, seeds=S, d=r['d'], lo=r['two'][0], hi=r['two'][1], t=time.time())
            json.dump(list(done.values()), open(OUT + '.tmp', 'w')); os.replace(OUT + '.tmp', OUT)
            print(time.strftime('%d/%m %H:%M:%S'), q, a, b, len(S), round(r['d'], 2), [round(v, 2) for v in r['two']], flush=True)
        except Exception as e: print(time.strftime('%d/%m %H:%M:%S'), a, b, repr(e), flush=True)
    time.sleep(30)
