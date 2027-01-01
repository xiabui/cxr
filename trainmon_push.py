"""trainmon_push.py -- thu thap tien do hang doi CXR cho trang giam sat (monitor_ui/index.html), 20 giay mot lan.
Ghi assets/cxr.json cho trang moi va gui ban tom tat toi TrainMon. Chi doc file va danh sach tien trinh; khong cham vao
viec huan luyen. Diem CPM tung hat giong hien ngay khi xong theo yeu cau tac gia (01/01/2027); so lan chay va cach
phan tich da chot truoc nen viec xem khong duoc dung de dung som hay doi cau hinh."""
import os, re, json, time, subprocess, urllib.request, statistics as st
H = os.path.expanduser('~'); W = H + '/workspace/cancer-detection/cxr_nodule'
OUT = H + '/wsl-ai-monitor/wsl_ai_monitor/static/dist/assets/cxr.json'; MEM = W + '/logs/monitor_mem.json'; LOG = W + '/logs/claude_status.log'
API = 'http://127.0.0.1:8765'
Q = [dict(id='cxr-full', name='Khử xương mạnh', why='Kênh khử xương mạnh (mức 0,76 so với 0,20 trong bài) có giúp RAD-DINO tìm nốt tốt hơn không?',
          arms=[('full', 'Khử xương mạnh, mạng U-Net')], done='FULL_DONE', fail='FULL_FAIL', sh='fullbsrun.sh'),
     dict(id='cxr-diag1', name='Bước 1: ảnh khử xương chuẩn', why='Với ảnh khử xương chuẩn BSE-JSRT, cách nạp kênh nào giúp được RAD-DINO?',
          arms=[('o2', 'Chỉ ảnh khử xương'), ('o3', 'Hai luồng: gốc và khử xương'), ('o3c', 'Hai luồng đối chứng: gốc và gốc'), ('o1', 'Trộn kênh như trong bài')],
          done='DIAG1_DONE', fail='DIAG1_FAIL', sh='diagrun1.sh')]
SEEDS = range(16); SLOTS = 2
NM = {'plain': 'Ảnh gốc', 'full': 'Khử xương mạnh', 'o2': 'Chỉ ảnh khử xương', 'o3': 'Hai luồng: gốc và khử xương', 'o3c': 'Hai luồng: gốc và gốc', 'o1': 'Trộn kênh, ảnh chuẩn'}
COMP = [('cxr-full', 'plain', 'full'), ('cxr-diag1', 'plain', 'o2'), ('cxr-diag1', 'o3c', 'o3'), ('cxr-diag1', 'plain', 'o1'), ('cxr-diag1', 'plain', 'o3c')]
def res(a, s):
    try: d = json.load(open(f'{W}/runs/results_ctl_{a}_d10_s{s}.json'))
    except (OSError, ValueError): return None
    return dict(cpm=100 * d['cpm'], s1=100 * d['sens_at']['1.0'], lv=[100 * d['subtlety_cpm'][str(i)] for i in range(1, 6)])
def comps():
    out = []
    for q, a, b in COMP:
        R = [dict(seed=s, a=x, b=y) for s in SEEDS for x, y in [(res(a, s), res(b, s))] if x and y]
        if R: out.append(dict(q=q, a=NM[a], b=NM[b], rows=R))
    return out
def rt(p):
    try: return open(os.path.expanduser(p), errors='ignore').read()
    except OSError: return ''
def sz(p):
    try: return os.path.getsize(os.path.expanduser(p))
    except OSError: return 0
def cnt(p):
    try: return len(os.listdir(p))
    except OSError: return 0
def job(name, state, pct=None, note='', finish=None): return dict(name=name, state=state, pct=pct, note=note, finish=finish)
prev = []
def jobs(now):
    """Cac viec ngoai huan luyen: tai du lieu, tai va thu mo hinh. Suy tu tep tren dia, khong dung den GPU."""
    J = []; vn = lambda x, k=1: f'{x:.{k}f}'.replace('.', ',')
    a, A = sz('~/ext/qure/bone_suppression.ts'), 417479853; ok = a == A and 'XONG' in rt('~/ext/qure/dl.log')
    J.append(job('Tải mô hình khử xương Qure.ai', 'done' if ok else 'run' if a else 'wait', round(100 * a / A), 'Đủ 417 MB, mã kiểm tra khớp bản gốc.' if ok else f'{a / 1e6:.0f}/417 MB'))
    b, B = sz('~/ext/vindr1024/vinbigdata-chest-xray-resized-png-1024x1024.zip'), 7887318550; up = subprocess.run(['pgrep', '-f', 'kaggle datasets download'], capture_output=True).returncode == 0
    prev.append((now, b)); del prev[:-7]; v = (b - prev[0][1]) / (now - prev[0][0]) if now > prev[0][0] else 0
    st1 = 'done' if b >= B and not up else 'run' if up else 'fail' if b else 'wait'
    J.append(job('Tải ảnh VinDr 1024 px', st1, int(100 * b / B), 'Đủ 7,9 GB.' if st1 == 'done' else f'{vn(b / 1e9)}/7,9 GB' + (f', {v / 1e6:.0f} MB/giây' if v > 0 else ''), now + (B - b) / v if st1 == 'run' and v > 0 else None))
    t = rt(W + '/logs/vindr1024.log'); n = cnt(W + '/data/vindr/images_1024'); end = 'KET THUC' in t; good = 'XONG\n' in t and 'TAI CHUA XONG' not in t
    m, l, h = re.search(r'thieu (\d+)', t), re.search(r'muc xam\): trung vi ([\d.]+)', t), re.search(r'phong len: trung vi ([\d.]+)', t)
    note = f'Thiếu {m[1]} ảnh. Lệch trung vị {l[1].replace(".", ",")} mức xám so với bản 512. Nét hơn {h[1].replace(".", ",")} lần.' if good and m and l and h else f'{n}/1.426 ảnh' if n else 'Tự chạy khi tải xong.'
    J.append(job('Đối chiếu 1.426 ảnh với bản 512 px', 'done' if good else 'fail' if end else 'run' if n else 'wait', round(100 * n / 1426), note))
    t = rt(W + '/logs/qure_infer.log'); n = cnt(W + '/data/jsrt/processed/images_bs_qure')
    try: k = json.load(open(W + '/runs/qure_qc.json'))['kq']; x, y = k['Qure']['mean'], k['U-Net manh, CHUA thay anh']['mean']
    except Exception: x = None
    if x: J.append(job('Thử Qure trên ảnh', 'done', 100, f'Khử xương {vn(x[0], 2)} (kênh mạnh {vn(y[0], 2)}). Giữ chi tiết {vn(x[1], 2)} (kênh mạnh {vn(y[1], 2)}).'))
    else: J.append(job('Thử Qure trên ảnh', 'fail' if 'Traceback' in t else 'run' if t else 'wait', round(100 * n / 247), f'{n}/247 ảnh JSRT' if t else 'Chờ 16 lần huấn luyện xong để có GPU.'))
    return J
def sh(*c): return subprocess.run(c, capture_output=True, text=True).stdout
def post(**k):
    urllib.request.urlopen(urllib.request.Request(API + '/api/runs/ingest', json.dumps(k).encode(), {'Content-Type': 'application/json'}), timeout=8).read()
try: mem = json.load(open(MEM))
except Exception: mem = {}
start, hist, ended, base = mem.get('start', {}), mem.get('hist', []), set(mem.get('ended', [])), mem.get('base', {})

def step():
    now = time.time(); procs = {}
    for l in sh('ps', '-eo', 'pid,etimes,pcpu,rss,args').splitlines():
        m = re.match(r'\s*(\d+)\s+(\d+)\s+([\d.]+)\s+(\d+)\s+python raddino_train3\.py .*--seed (\d+).*--tag ctl_(\w+?)_d10_s\d+', l)
        if m: procs[f'{m[6]}_{m[5]}'] = dict(pid=int(m[1]), elapsed=int(m[2]), cpu=float(m[3]), ram_mb=int(m[4]) // 1024, seed=int(m[5]), arm=m[6])
    for k, p in procs.items(): start[k] = now - p['elapsed']
    queues, plist = [], []
    for q in Q:
        up = subprocess.run(['pgrep', '-f', r'bash \./' + re.escape(q['sh'])], capture_output=True).returncode == 0
        cells, dur = {}, []
        for a, _ in q['arms']:
            for s in SEEDS:
                k = f'{a}_{s}'; f = f'{W}/runs/scores_ctl_{a}_d10_s{s}.json'
                if os.path.exists(f):
                    e = os.path.getmtime(f); b = start.get(k); cells[k] = dict(seed=s, state='done', start=b, end=e)
                    if b and e > b: dur.append(e - b)
                elif k in procs: cells[k] = dict(seed=s, state='run', start=start[k])
                elif start.get(k): cells[k] = dict(seed=s, state='fail', start=start[k])   # da chay ma khong con tien trinh, khong co ket qua
                else: cells[k] = dict(seed=s, state='wait')
        per = st.median(dur) if dur else 24 * 60; done = sum(c['state'] == 'done' for c in cells.values()); free = []
        for k, c in cells.items():
            if c['state'] != 'run': continue
            p = procs[k]
            try: fo = len(re.findall(r'^=== Fold \d+/10', open(f'{W}/logs/ctl_{k.rsplit("_", 1)[0]}_d10_s{c["seed"]}.log').read(), re.M))
            except OSError: fo = 0
            c['pct'] = round(min(99, 100 * p['elapsed'] / per)); c['finish'] = max(now + 30, start[k] + per); free.append(c['finish'])
            plist.append({**p, 'name': dict(q['arms'])[p['arm']], 'fold': fo or None, 'pct': c['pct'], 'finish': c['finish'], 'start': start[k]})
        free = sorted(free + [now] * max(0, SLOTS - len(free))); wait = sum(c['state'] == 'wait' for c in cells.values())
        for _ in range(wait): free[0] += per; free.sort()
        tot = len(cells); failed = sum(c['state'] == 'fail' for c in cells.values()) or int(os.path.exists(f'{H}/{q["fail"]}') and (up or done > 0))
        state = 'done' if done == tot else 'run' if up else 'fail' if (done or failed) else 'wait'
        queues.append(dict(id=q['id'], name=q['name'], why=q['why'], state=state, total=tot, done=done, running=len([1 for c in cells.values() if c['state'] == 'run']), failed=failed,
                           per_sec=per, measured=len(dur), finish=max(free) if state == 'run' else None, work_sec=tot / SLOTS * per,
                           arms=[dict(id=a, name=n, cells=[cells[f'{a}_{s}'] for s in SEEDS]) for a, n in q['arms']]))
        if (up or done) and q['id'] not in ended:
            left = max(0, max(free) - now); b = dict(run_id=q['id'], name='CXR - ' + q['name'], framework='RAD-DINO', cwd=W, log_path=LOG, source='claude', step=done, total_steps=tot,
                progress_pct=round(100 * done / tot, 1), speed=f'{per / 60:.0f} phút/lần', command=q['why'])
            if state in ('done', 'fail'): post(event='finish', exit_code=0 if state == 'done' and not failed else 1, eta='', **b); ended.add(q['id'])
            else: post(event='update', status='running', eta='%dg%02dp' % (left // 3600, left % 3600 // 60), **b)
    d = json.load(urllib.request.urlopen(API + '/api/state', timeout=8))['hardware']; g = d['gpus'][0] if d['gpus'] else {}; s = d['system']
    try: hot = int('Not' not in sh('/usr/lib/wsl/lib/nvidia-smi', '--query-gpu=clocks_throttle_reasons.sw_thermal_slowdown', '--format=csv,noheader'))
    except Exception: hot = None
    hist.append([round(now)] + [g.get(k) for k in ('utilization_gpu', 'temperature_c', 'power_draw_w', 'clock_sm_mhz', 'memory_used_mb')] + [s['cpu_pct'], s['ram_used_gb'], hot]); del hist[:-4320]
    b = [h for h in hist if (h[1] or 0) > 80][:15]                 # moc ban dau: 5 phut dau co tai, giu nguyen ve sau
    if not base and len(b) == 15: base.update(t=b[0][0], clock=st.mean(h[4] for h in b), power=st.mean(h[3] for h in b), temp=st.mean(h[2] for h in b))
    try: log = [x.rstrip('\n') for x in open(LOG) if x.strip()][-60:]
    except OSError: log = []
    try: plan = json.load(open(W + '/logs/claude_plan.json'))
    except Exception: plan = {}
    for p, o in ((OUT, dict(t=now, queues=queues, procs=plist, hist=hist, log=log, plan=plan, base=base, comps=comps(), jobs=jobs(now))), (MEM, dict(start=start, hist=hist, ended=sorted(ended), base=base))):
        open(p + '.tmp', 'w').write(json.dumps(o, ensure_ascii=False)); os.replace(p + '.tmp', p)
while True:
    try: step()
    except Exception as e: print(time.strftime('%d/%m %H:%M:%S'), repr(e), flush=True)
    time.sleep(20)
