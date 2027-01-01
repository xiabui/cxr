"""make_gallery.py -- anh xem cho monitor_ui/anh.html. Dao sang toi ve kieu X-quang thuong (phoi toi). Chi de xem. CPU."""
import os, json, cv2, pandas as pd
P = 'data/jsrt/processed/'; O = os.path.expanduser('~/wsl-ai-monitor/wsl_ai_monitor/static/dist/assets/bs/')
V = {'g': 'images', 'cu': 'images_bs', 'manh': 'images_bs_full', 'chuan': 'images_bs_ref'}
non = set(json.load(open('runs/diag_step1_nopair.json'))['no_pair']); lab = pd.read_csv(P + 'labels_processed.csv'); N = {}
for _, r in lab.iterrows(): N[os.path.splitext(str(r['filename']))[0]] = r
idx = []
for k in V: os.makedirs(O + k, exist_ok=True)
for f in sorted(os.listdir(P + 'images')):
    s = f[:-4]; r = N.get(s)
    for k, d in V.items():
        if k == 'chuan' and s in non: continue
        cv2.imwrite(f'{O}{k}/{s}.jpg', 255 - cv2.imread(f'{P}{d}/{f}', 0), [cv2.IMWRITE_JPEG_QUALITY, 88])
    e = dict(id=s, ref=s not in non)
    if r is not None and r['x'] == r['x'] and s.startswith('JPCLN'): e.update(x=round(float(r['x']), 1), y=round(float(r['y']), 1), sub=int(r['subtlety']), mm=float(r['diameter_mm']))
    idx.append(e)
json.dump(idx, open(O + 'index.json', 'w')); print(len(idx), 'co not', sum('x' in e for e in idx), idx[:2])
