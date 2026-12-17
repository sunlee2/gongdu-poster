# -*- coding: utf-8 -*-
"""云端每日推送（GitHub Actions 用）：markdown 可点击链接 + 内网 H5

幂等双保险：
1. 仓库标记文件 state/pushed/<date>.md —— 真实推送成功后写入，任何后续运行见标即跳过
2. 当天运行列表检查 —— success 直接跳过；in_progress/queued 仅当对方是 18:28~18:31
   启动的「活跃推送者」（本地 dispatch）才跳过（12-14 教训：把自己/迟到的 schedule
   算进去会导致全员互跳、整天漏发）

准点保障：event=schedule 的运行（电脑关机日的云端正点通道）睡等到 18:30:05 再检查、
再推送；迟到启动则立即补发。GitHub 队列延迟由双 schedule（17:55 + 18:35 CST）兜住。
"""
import os, json, sys, time, base64, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta

WEBHOOK = os.environ.get('WECOM_WEBHOOK', '')
PROBE = os.environ.get('PROBE', 'false').lower() == 'true'
HERE = os.path.dirname(os.path.abspath(__file__))
SCHED = os.path.join(HERE, '..', 'data', 'schedule.json')
GH = os.environ.get('GH_TOKEN', '')
REPO = os.environ.get('GITHUB_REPOSITORY', 'sunlee2/gongdu-poster')
API = 'https://api.github.com/repos/' + REPO
HDRS = {'Authorization': '***' + GH, 'User-Agent': 'gongdu',
        'Accept': 'application/vnd.github+json', 'Content-Type': 'application/json'}


def cst_now():
    return datetime.now(timezone(timedelta(hours=8)))


def send(content, msgtype='markdown'):
    body = json.dumps({'msgtype': msgtype, msgtype: {'content': content}}).encode('utf-8')
    req = urllib.request.Request(WEBHOOK, data=body, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        resp = json.loads(r.read().decode())
        print('webhook:', r.status, resp, flush=True)
        if resp.get('errcode') != 0:
            print('PUSH_FAILED errcode!=0，不写标记，交给兜底', flush=True)
            sys.exit(2)


def send_image(path):
    import hashlib
    d = open(path, 'rb').read()
    body = json.dumps({'msgtype': 'image', 'image': {'base64': base64.b64encode(d).decode(), 'md5': hashlib.md5(d).hexdigest()}}).encode('utf-8')
    req = urllib.request.Request(WEBHOOK, data=body, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as r:
        print('webhook img:', r.status, r.read().decode(), flush=True)


def marker_exists(today):
    url = f'{API}/contents/state/pushed/{today}.md'
    try:
        urllib.request.urlopen(urllib.request.Request(url, headers=HDRS), timeout=30)
        return True
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return False
        raise


def write_marker(today, day):
    url = f'{API}/contents/state/pushed/{today}.md'
    body = json.dumps({'message': f'push marker {today} day{day}',
                       'content': base64.b64encode(f'Day {day} pushed {today}\n'.encode()).decode(),
                       'branch': 'main'}).encode('utf-8')
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, data=body, method='PUT', headers=HDRS), timeout=30)
        print('marker written:', r.status, flush=True)
    except Exception as e:
        print('marker write failed:', e, flush=True)


if PROBE:
    send('【年轮·通道自检】云端推送链路测试，本条为自检消息，请忽略。')
    sys.exit(0)

today = cst_now().strftime('%Y-%m-%d')
s = json.load(open(SCHED, encoding='utf-8'))
hit = next((d for d in s['days'] if d['date'] == today), None)
if not hit:
    print('NO_DATA', today, flush=True); sys.exit(0)
n = int(hit['day'])

# —— schedule 触发的运行（关机日云端通道）：睡等到 18:30:05 准点 ——
if os.environ.get('GITHUB_EVENT_NAME') == 'schedule':
    delta = (cst_now().replace(hour=18, minute=30, second=5, microsecond=0) - cst_now()).total_seconds()
    if delta > 0:
        print(f'schedule run, wait {int(delta)}s until 18:30:05 CST', flush=True)
        time.sleep(delta)

# —— 幂等检查 ——
if GH:
    try:
        if marker_exists(today):
            print('ALREADY_PUSHED_MARKER', today, flush=True); sys.exit(0)
    except Exception as e:
        print('marker check failed, proceed:', e, flush=True)
    try:
        req = urllib.request.Request(API + '/actions/runs?per_page=30', headers=HDRS)
        runs = json.load(urllib.request.urlopen(req, timeout=30)).get('workflow_runs', [])
        self_run = os.environ.get('GITHUB_RUN_ID', '')
        for r in runs:
            if r.get('name') != 'daily-push' or str(r.get('id')) == self_run:
                continue
            try:
                created = datetime.fromisoformat(r.get('created_at', '').replace('Z', '+00:00')) + timedelta(hours=8)
            except Exception:
                continue
            if created.strftime('%Y-%m-%d') != today:
                continue
            if r.get('conclusion') == 'success':
                print('ALREADY_PUSHED_TODAY', r['id'], 'success', flush=True); sys.exit(0)
            if r.get('status') in ('in_progress', 'queued'):
                t = created.strftime('%H:%M')
                if '18:28' <= t <= '18:31':
                    print('ALREADY_PUSHED_TODAY', r['id'], 'active-dispatch', flush=True); sys.exit(0)
    except Exception as e:
        print('idempotency check failed, proceed:', e, flush=True)

if n == 1:
    intro = ("Hi~导师伙伴们，大家好！\n"
             "👀我是你们的新朋友😊年轮，也是导师成长营的运营小助手~\n"
             "🌳树长一圈，我陪你们成长一段~\n"
             "未来我将一起陪伴大家共同学习~⛳\n"
             "即日起，西安公司高绩效教练·导师成长营4期-共读计划学习启动\n"
             "📕本期共读《第二座山》")
    send(intro, 'text')
    img = os.path.join(HERE, '..', 'kickoff.png')
    if os.path.exists(img):
        send_image(img)
_base = hit['link'].split('?')[0]
if n <= 20:
    _base = _base.replace('day' + hit['day'] + '.html', 'day' + hit['day'] + '_qr.html')
link = _base + '?v=' + str(int(cst_now().timestamp()))
content = (f"🌙 晚间共读 · 《第二座山》\n"
           f"👀{hit.get('intro', '')}\n"
           f"🎧 [点击收听“{hit.get('badge', hit['chapter'])}”第{n}天共读]({link})\n"
           f"📜听完后在本群分享你的“心得漫步”吧~（次日19:00前）\n"
           f"💪每日一学 成长在日常")
send(content)
if GH:
    write_marker(today, hit['day'])
