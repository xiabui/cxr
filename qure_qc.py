"""qure_qc.py -- thu mo hinh khu xuong cua Qure.ai bang CHAT LUONG ANH (docs/protocol_diagnostic.md, Sua doi 2).

  --stage infer : GPU. Tu kiem voi vi du cua tac gia, roi sinh kenh JSRT (images_bs_qure) va 30 anh VinDr.
  --stage qc    : CPU. Do 120 cap nhu gen_bs_full.py, luu runs/qure_qc.json va hai anh ghep de xem.
Khong doc nhan not, khong doc ket qua phat hien.
"""
import os, sys, json, argparse, cv2, yaml, numpy as np
from concurrent.futures import ThreadPoolExecutor
cv2.setNumThreads(1); sys.path.insert(0, '.')
from src.preprocess import read_jsrt_img, maybe_invert, apply_clahe
ap = argparse.ArgumentParser(); ap.add_argument('--stage', required=True, choices=['infer', 'qc']); ap.add_argument('--device', default='cuda'); a = ap.parse_args()
cfg = yaml.safe_load(open('configs/jsrt_10fold.yaml')); d, pp = cfg['data'], cfg['preprocess']; proc = d['processed_dir']
idir = os.path.join(d['root'], d['images_dir']); W = os.path.expanduser('~/ext/qure/'); OUT = f'{proc}/images_bs_qure'; VO = 'data/vindr/qure_thu'
files = [f for f in sorted(os.listdir(idir)) if f.lower().endswith(('.img', '.png', '.jpg', '.jpeg'))]; stem = lambda f: os.path.splitext(f)[0]
rd = lambda p: cv2.imread(p, 0).astype(np.float32) / 255
prep = lambda x: cv2.resize(apply_clahe(x, pp['clahe_clip'], pp['clahe_grid']), (512, 512))
vin = sorted(os.listdir('data/vindr/images')); vin = [vin[i] for i in np.random.RandomState(0).permutation(len(vin))[:30]]
phoi_sang = lambda x: np.median(x[200:330, 110:200]) > np.median(x[200:330, 236:276])   # phoi so voi trung that, anh 512

if a.stage == 'infer':
    import torch
    net = torch.jit.load(W + 'bone_suppression.ts', map_location=a.device).eval()
    def bone(x):                          # x: xuong SANG, thang bat ky -> (thanh phan xuong tren thang cua x, 1024 px)
        y = cv2.resize(x.astype(np.float32), (1024, 1024), interpolation=cv2.INTER_AREA if x.shape[0] >= 1024 else cv2.INTER_CUBIC)
        lo, hi = float(y.min()), float(y.max())
        with torch.no_grad(): b = net(torch.from_numpy((y - lo) / (hi - lo + 1e-10))[None, None].to(a.device))[0][0, 0].float().cpu().numpy()
        return b, hi - lo
    b, _ = bone(cv2.imread(W + 'JPCLN030.png', -1)); ref = cv2.imread(W + 'JPCLN030_bone.png', 0).astype(np.float32)
    e = np.abs(np.clip(b, 0, 1) * 255 - ref).mean(); print('tu kiem: lech TB so voi vi du cua tac gia (muc xam)', round(float(e), 3)); assert e < 1
    os.makedirs(OUT, exist_ok=True); os.makedirs(VO, exist_ok=True)
    load = lambda f: (f, maybe_invert(read_jsrt_img(os.path.join(idir, f))).astype(np.float32))
    def save(f, raw, b, s):               # raw: phoi sang, nen xuong TOI; bo xuong = cong lai phan xuong
        o = rd(f'{proc}/images/{stem(f)}.png'); assert np.abs(prep(raw) - o).mean() < .01, f
        x = prep(np.clip(raw + s * cv2.resize(b, raw.shape[::-1]), 0, 1).astype(np.float32)); cv2.imwrite(f'{OUT}/{stem(f)}.png', (x * 255).astype(np.uint8))
    todo = [f for f in files if not os.path.exists(f'{OUT}/{stem(f)}.png')]
    with ThreadPoolExecutor(3) as ex:
        for i in range(0, len(todo), 12):  # tung lo 12 anh de khong giu nhieu anh 2048 px trong RAM
            J = []
            for f, raw in ex.map(load, todo[i:i + 12]): J.append(ex.submit(save, f, raw, *bone(1 - raw)))
            [j.result() for j in J]; print('JSRT', min(i + 12, len(todo)), '/', len(todo), flush=True)
    for f in vin:
        x = rd('data/vindr/images/' + f); inv = phoi_sang(x); x = 1 - x if inv else x; b, s = bone(x)
        y = np.clip(x - s * cv2.resize(b, (512, 512), interpolation=cv2.INTER_AREA), 0, 1)
        cv2.imwrite(f'{VO}/{f}', (np.hstack([x, y]) * 255).astype(np.uint8))
    print('XONG', len(os.listdir(OUT)), len(os.listdir(VO)))
else:
    hp = lambda x: x - cv2.GaussianBlur(x, (0, 0), 25); dai = lambda x: cv2.GaussianBlur(x, (0, 0), 2) - cv2.GaussianBlur(x, (0, 0), 12)
    yy, xx = np.mgrid[:512, :512]; roi = (yy > 60) & (yy < 440) & (xx > 50) & (xx < 462)
    ten = {os.path.splitext(f)[0].lower(): f for f in os.listdir('data/bone_shadow/JSRT/JSRT')}
    DIR = {'U-Net trong bai': 'images_bs', 'U-Net manh, da thay anh': 'images_bs_full', 'U-Net manh, CHUA thay anh': 'images_bs_full_hold', 'Qure': 'images_bs_qure', 'BSE-JSRT (chuan)': 'images_bs_ref'}
    DIR = {n: v for n, v in DIR.items() if os.path.isdir(f'{proc}/{v}')}   # thieu kenh nao thi bo qua kenh do
    def one(f):
        k = ten.get(stem(f).lower())
        if not k: return None
        o = rd(f'{proc}/images/{stem(f)}.png'); s, t = (rd(f'data/bone_shadow/{p}/{k}') for p in ('JSRT/JSRT', 'BSE_JSRT/BSE_JSRT')); t = hp(prep(t) - prep(s))
        m = cv2.GaussianBlur(np.abs(t), (0, 0), 3); lo, hi = np.quantile(m[roi], [.3, .7]); X, K = roi & (m >= hi), roi & (m <= lo); L = lambda x: cv2.Laplacian(x, cv2.CV_32F)[K].var()
        r = []
        for v in DIR.values():
            y = rd(f'{proc}/{v}/{stem(f)}.png'); z = hp(y - o)[roi]; tt = t[roi]
            r.append([1 - dai(y)[X].var() / dai(o)[X].var(), L(y) / L(o), (z * tt).sum() / (tt * tt).sum(), np.corrcoef(z, tt)[0, 1]])
        return r
    with ThreadPoolExecutor(4) as ex: R = np.array([r for r in ex.map(one, files[1::2]) if r])
    print('cap', len(R)); print(f"{'':28s} muc khu | giu chi tiet | he so BSE | tuong quan"); res = {}
    rng = np.random.default_rng(0); I = rng.integers(0, len(R), (2000, len(R)))
    for j, n in enumerate(DIR):
        c = np.percentile(R[:, j][I].mean(1), [2.5, 97.5], axis=0); res[n] = dict(mean=R[:, j].mean(0).tolist(), ci=c.tolist())
        print(f'{n:28s}', '  '.join(f'{m:.2f} [{l:.2f}; {h:.2f}]' for m, l, h in zip(R[:, j].mean(0), *c)))
    json.dump(dict(n=len(R), cot=['muc_khu', 'giu_chi_tiet', 'he_so_BSE', 'tuong_quan'], kq=res), open('runs/qure_qc.json', 'w'), indent=1)
    if 'Qure' not in DIR: sys.exit('CHUA co kenh Qure, khong ghep anh')
    S = [stem(files[i]) for i in np.random.RandomState(0).permutation(len(files))[:12]]; print('JSRT xem:', S)
    hang = lambda s: np.hstack([255 - cv2.imread(f'{proc}/{v}/{s}.png', 0) for v in ('images', 'images_bs_full_hold', 'images_bs_qure')])
    cv2.imwrite('qure_jsrt.jpg', np.vstack([np.hstack([hang(S[i]), np.full((512, 12), 255, np.uint8), hang(S[i + 1])]) for i in range(0, 12, 2)]), [1, 85])
    V = [cv2.resize(cv2.imread(f'{VO}/{f}', 0), (640, 320), interpolation=cv2.INTER_AREA) for f in vin]
    cv2.imwrite('qure_vindr.jpg', np.vstack([np.hstack(V[i:i + 3]) for i in range(0, 30, 3)]), [1, 85])
