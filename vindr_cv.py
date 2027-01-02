"""vindr_cv.py -- thi nghiem xac nhan tren VinDr (docs/protocol_diagnostic.md, Sua doi 4).

  --stage channel : GPU. data/vindr/cv_g (g) va cv_q (q) tu anh 512 px cua bai + thanh phan xuong cua Qure.
  --stage features: GPU. features_vcv_plain = F[g,g,g], features_vcv_qure = F[g,q,g], kem coords.json.
  --stage gate    : CPU. Kiem hai kenh va hai bo dac trung, ghep anh de xem; dat thi ghi runs/vcv_gate.json.
  --stage rescore : CPU. runs/scores_vcv_{plain,qure}_s* (khop theo mm) -> runs/scores_vcvm{0,14,21}_* va _v2m14_* (khop theo hop).
Khong doc ket qua phat hien truoc --stage rescore.
"""
import os, sys, json, glob, argparse, cv2, numpy as np
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
cv2.setNumThreads(1); sys.path.insert(0, '.')
V, FE = 'data/vindr', {'plain': 'features_vcv_plain', 'qure': 'features_vcv_qure'}
rd = lambda p: cv2.imread(p, cv2.IMREAD_GRAYSCALE)
def clahe(u8): return cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(u8)     # nhu external_vindr.preprocess
def match(peaks, boxes, m):          # quy tac cua external_vindr.py: hop DAU TIEN chua dinh
    best, fps = [0.0] * len(boxes), []
    for x, y, s in peaks:
        k = next((i for i, (a, b, c, d) in enumerate(boxes) if a - m <= x <= c + m and b - m <= y <= d + m), -1)
        if k >= 0: best[k] = max(best[k], s)
        else: fps.append(s)
    return best, fps

def rescore(path):
    import vindr_labels as L
    S = json.load(open(path)); name = os.path.basename(path)[len('scores_vcv_'):-5]; st = S['stride']; note = []
    for lab, gtf, m in (('m14', 'vindr_gt.json', 14), ('m0', 'vindr_gt.json', 0), ('m21', 'vindr_gt.json', 21), ('v2m14', 'vindr_gt_v2.json', 14)):
        J = json.load(open(f'{V}/{gtf}')); G, reg = J['gt'], J.get('regions', {}); assert {r['image'] for r in S['images']} == set(G); R = []
        for r in S['images']:
            pk = [(x * st, y * st, s) for x, y, s in r['peaks']]; g = G[r['image']]; bx = [n['box'] for n in g]
            best, fps = L.match_points(pk, bx, m, reg.get(r['image'], ())) if lab == 'v2m14' else match(pk, bx, m)
            R.append({'image': r['image'], 'nodules': [{'score': float(b), 'subtlety': n['n_rad'] if n.get('n_rad', 0) <= 3 else 0} for b, n in zip(best, g)], 'fps': [float(v) for v in fps]})
        f = np.sort(np.concatenate([r['fps'] for r in R]))[::-1]; thr = f[4 * len(R) - 1]
        cut = max([r['peaks'][-1][2] for r in S['images'] if len(r['peaks']) >= 64], default=0.0); assert cut < thr, ('CHAM GIOI HAN 64 DINH', name, cut, thr); note.append(round(float(cut / thr), 2))
        json.dump({**{k: v for k, v in S.items() if k != 'images'}, 'tag': f'vcv{lab}_{name}', 'margin': m, 'gt_file': gtf, 'n_images': len(R), 'n_nodules': sum(len(r['nodules']) for r in R), 'images': R}, open(f'runs/scores_vcv{lab}_{name}.json', 'w'))
        sc = np.array([n['score'] for r in R for n in r['nodules']]); lv = np.array([n['subtlety'] for r in R for n in r['nodules']])   # CPM: cung quy tac nguong voi raddino_train3.py
        H = {q: (sc >= f[int(round(len(R) * q)) - 1]) & (sc > 0) for q in (.125, .25, .5, 1.0, 2.0, 4.0)}; mean = lambda m: float(np.mean([h[m].mean() for h in H.values()]))
        json.dump({'cpm': mean(lv >= 0), 'sens_at': {str(q): float(h.mean()) for q, h in H.items()}, 'subtlety_cpm': {str(l): mean(lv == l) for l in (1, 2, 3)}, 'margin': m, 'gt_file': gtf, 'seed': S['seed'], 'feat_dir': S['feat_dir'],
                   'epochs': S['epochs'], 'drop': S['drop'], 'n_images': len(R), 'n_nodules': len(sc)}, open(f'runs/results_vcv{lab}_{name}.json', 'w'), indent=1)
    return name, note

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--stage', required=True, choices=['channel', 'features', 'gate', 'rescore']); ap.add_argument('--only', default='*_s*', help='vd plain_s0'); a = ap.parse_args()
    if a.stage == 'rescore':
        with ProcessPoolExecutor(6) as ex:
            for r in ex.map(rescore, sorted(glob.glob(f'runs/scores_vcv_{a.only}.json'))): print(*r, flush=True)
        return
    GT = json.load(open(f'{V}/vindr_gt.json'))['gt']; ids = sorted(GT); assert len(ids) == 1426
    if a.stage == 'channel':
        import torch; torch.cuda.set_per_process_memory_fraction(0.5)
        net = torch.jit.load(os.path.expanduser('~/ext/qure/bone_suppression.ts'), map_location='cuda').eval()
        for d in ('cv_g', 'cv_q'): os.makedirs(f'{V}/{d}', exist_ok=True)
        load = lambda i: (i, rd(f'{V}/images/{i}.png'), rd(f'{V}/images_1024/{i}.png'))
        def save(i, o, b):                # o: phoi SANG, xuong TOI -> bo xuong = cong lai thanh phan xuong
            q = np.clip(o.astype(np.float32) / 255 + cv2.resize(b, (512, 512), interpolation=cv2.INTER_AREA), 0, 1)
            cv2.imwrite(f'{V}/cv_g/{i}.png', clahe(o)); cv2.imwrite(f'{V}/cv_q/{i}.png', clahe((q * 255).round().astype(np.uint8)))
        todo = [i for i in ids if not (os.path.exists(f'{V}/cv_q/{i}.png') and os.path.exists(f'{V}/cv_g/{i}.png'))]
        with ThreadPoolExecutor(3) as ex:
            for k in range(0, len(todo), 24):
                J = []
                for i, o, x in ex.map(load, todo[k:k + 24]):
                    assert o.shape == (512, 512) and x.shape == (1024, 1024), i
                    c = np.corrcoef(cv2.resize(x, (512, 512), interpolation=cv2.INTER_AREA).ravel(), o.ravel())[0, 1]; assert c < -.99, ('chieu sang toi', i, c)
                    y = x.astype(np.float32) / 255; lo, hi = float(y.min()), float(y.max())
                    with torch.no_grad(): b = net(torch.from_numpy((y - lo) / (hi - lo + 1e-10))[None, None].cuda())[0][0, 0].float().cpu().numpy()
                    J.append(ex.submit(save, i, o, b * (hi - lo)))
                [j.result() for j in J]; print(k + len(J), '/', len(todo), flush=True)
        print('XONG', len(os.listdir(f'{V}/cv_g')), len(os.listdir(f'{V}/cv_q')))
    elif a.stage == 'features':
        import torch, raddino_extract2 as X; torch.cuda.set_per_process_memory_fraction(0.5); net, pr = X.load_model('cuda')
        for p in FE.values(): os.makedirs(p, exist_ok=True)
        C = {f'{i}_v0': [{'x': n['cx'], 'y': n['cy'], 'subtlety': n.get('n_rad', 0), 'diameter_mm': float('nan')} for n in GT[i]] for i in ids}
        for k, i in enumerate(ids):
            g, q = rd(f'{V}/cv_g/{i}.png'), rd(f'{V}/cv_q/{i}.png')
            for n, ch in (('plain', [g, g, g]), ('qure', [g, q, g])): np.save(f'{FE[n]}/{i}_v0.npy', X.encode_rgb(net, pr, np.stack(ch, -1), 'cuda').astype(np.float16))
            if k % 100 == 0: print(k, flush=True)
        for p in FE.values(): json.dump({'variants': 1, 'size': 512, 'use_bs': p.endswith('qure'), 'coords': C}, open(p + '/coords.json', 'w'))
        print('XONG')
    else:
        import yaml; cfg = yaml.safe_load(open('configs/jsrt_10fold.yaml')); assert cfg['preprocess']['clahe_clip'] == 2.0 and cfg['preprocess']['clahe_grid'] == 8
        A, B = [open(p + '/coords.json').read() for p in FE.values()]; assert json.loads(A)['coords'].keys() == json.loads(B)['coords'].keys() and A.split('"coords"')[1] == B.split('"coords"')[1]
        def one(i):
            o, g, q = rd(f'{V}/images/{i}.png'), rd(f'{V}/cv_g/{i}.png'), rd(f'{V}/cv_q/{i}.png'); assert (g == clahe(o)).all(), i
            f, h = [np.load(f'{p}/{i}_v0.npy').astype(np.float32) for p in FE.values()]; assert f.shape == h.shape == (768, 37, 37) and np.isfinite(f).all() and np.isfinite(h).all(), i
            lap = lambda z: cv2.Laplacian(z.astype(np.float32), cv2.CV_32F).var()
            return float(np.abs(g.astype(float) - q).mean()), float(np.linalg.norm(f - h) / np.linalg.norm(f)), float(np.corrcoef(g.ravel(), q.ravel())[0, 1]), float(lap(q) / lap(g))
        with ThreadPoolExecutor(6) as ex: R = np.array(list(ex.map(one, ids)))
        for n, c in zip(('lech xam', 'lech dac trung', 'tuong quan g-q', 'do net q/g'), R.T): print(f'{n:16s}', np.percentile(c, [0, 5, 50, 95, 100]).round(3))
        assert R[:, 0].min() > 0 and R[:, 1].min() > 0, 'co anh khong doi gi'
        top = np.argsort(-R[:, 1])[:12]; rnd = np.random.RandomState(1).permutation(len(ids))[:12]; T = lambda i: np.hstack([255 - cv2.resize(rd(f'{V}/{d}/{ids[i]}.png'), (400, 400), interpolation=cv2.INTER_AREA) for d in ('cv_g', 'cv_q')])
        for nm, S in (('lon', top), ('ngau', rnd)): cv2.imwrite(f'vcv_{nm}.jpg', np.vstack([np.hstack([T(i) for i in S[r:r + 3]]) for r in range(0, 12, 3)]), [1, 85])
        json.dump({'n': len(ids), 'n_box': sum(map(len, GT.values())), 'pct_0_5_50_95_100': {n: np.percentile(c, [0, 5, 50, 95, 100]).tolist() for n, c in zip(('gray', 'feat', 'corr', 'sharp'), R.T)}, 'top': [ids[i] for i in top]}, open('runs/vcv_gate.json', 'w'), indent=1); print('CONG DAT', len(ids), sum(map(len, GT.values())))
if __name__ == '__main__': main()
