"""vindr_fix9_merge.py -- thay ban ghi cua 9 anh VinDr da sua chieu sang toi vao cac file diem ngoai. CPU.

    python vindr_fix9_merge.py --src runs --out <thu muc>   # ghi ban da sua ra thu muc khac, khong dung toi src
Dinh cua 9 anh: runs/vindr_fix9_peaks.json (cu_* = anh sai chieu, moi_* = anh da sua), sinh boi vindr_fix9.py."""
import os, json, argparse
import vindr_labels as L
ap = argparse.ArgumentParser(); ap.add_argument('--src', default='runs'); ap.add_argument('--out', required=True); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
P = json.load(open('runs/vindr_fix9_peaks.json')); G1, G2 = (json.load(open(f'data/vindr/vindr_gt{s}.json')) for s in ('', '_v2'))
def dau(peaks, boxes, m):                       # dung quy tac cua external_vindr.py: hop DAU TIEN chua dinh
    best, fps = [0.0] * len(boxes), []
    for x, y, s in peaks:
        k = next((i for i, b in enumerate(boxes) if b[0] - m <= x <= b[2] + m and b[1] - m <= y <= b[3] + m), None)
        if k is None: fps.append(s)
        else: best[k] = max(best[k], s)
    return best, fps
JOB = [('vindr', 'vindr', 0, 'dau', G1), ('vindr_m7', 'vindr', 7, 'dau', G1), ('vindr_m14', 'vindr', 14, 'dau', G1), ('vindr_m21', 'vindr', 21, 'dau', G1), ('vindr_cpu_m21', 'vindr', 21, 'dau', G1),
       ('plain_m14', 'plain', 14, 'dau', G1), ('plain_m21', 'plain', 21, 'dau', G1), ('vindr_old_m14', 'vindr', 14, 'gan', G1), ('vindr_old_m21', 'vindr', 21, 'gan', G1), ('vindr_v2_m14', 'vindr', 14, 'gan', G2)]
for tag, arm, m, rule, G in JOB:
    S = json.load(open(f'{a.src}/scores_{tag}.json')); I = {r['image']: k for k, r in enumerate(S['images'])}
    def rec(r):
        b = [x['box'] for x in G['gt'][r['image']]]; best, fps = dau(r['peaks'], b, m) if rule == 'dau' else L.match_points(r['peaks'], b, m, G.get('regions', {}).get(r['image'], ()))
        o = dict(image=r['image'], nodules=[dict(score=s, subtlety=0) for s in best], fps=fps)
        return {**o, 'peaks': r['peaks']} if 'peaks' in S['images'][0] else o
    may = 'cpu' in tag or 'old' in tag or 'v2' in tag; fp = sorted((s for r in S['images'] for s in r['fps']), reverse=True); san = fp[round(4 * len(S['images'])) - 1]
    for r in map(rec, P['cu_' + arm]):           # cong: anh CU phai ra dung ban ghi da luu. File goc chay CPU: khop tuyet doi; chay GPU: moi dinh tren nguong thap nhat (4 FP/anh) lech duoi 0,005
        q = S['images'][I[r['image']]]; e = 1e-5 if may else .005; lim = -1 if may else san
        for x, y in (([n['score'] for n in r['nodules']], [n['score'] for n in q['nodules']]), *((sorted(u['fps'], reverse=True), sorted(v['fps'], reverse=True)) for u, v in ((r, q), (q, r)))):
            x = [v for v in x if v > lim + e]; assert len(y) >= len(x) and all(abs(u - v) < e for u, v in zip(x, y)), (tag, r['image'], x[:5], y[:5])
    for r in map(rec, P['moi_' + arm]): S['images'][I[r['image']]] = r
    S['fix9'] = True; R = S['fp_rates']; fp = sorted((s for r in S['images'] for s in r['fps']), reverse=True); nd = [n['score'] for r in S['images'] for n in r['nodules']]; assert len(nd) == S['n_nodules']
    sens = {str(f): sum(s >= fp[round(len(S['images']) * f) - 1] and s > 0 for s in nd) / len(nd) for f in R}; cpm = sum(sens.values()) / len(R)
    json.dump(S, open(f'{a.out}/scores_{tag}.json', 'w')); rp = f'{a.src}/results_{tag}.json'; cu = None
    if os.path.exists(rp): d = json.load(open(rp)); cu = d['cpm']; d.update(cpm=cpm, sens_at=sens, fix9=True); json.dump(d, open(f'{a.out}/results_{tag}.json', 'w'), indent=2)
    print(f'{tag:16s} CPM cu', f'{100 * cu:.3f}' if cu is not None else '  -   ', f'moi {100 * cpm:.3f}', '| 1 FP/anh', round(100 * sens['1.0'], 2))
