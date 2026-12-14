# -*- coding: utf-8 -*-
"""云端每日推送（GitHub Actions 用）：markdown 可点击链接 + 内网 H5"""
import os, json, sys, urllib.request
from datetime import datetime, timezone, timedelta

WEBHOOK = os.environ.get('WECOM_WEBHOOK', '')
PROBE = os.environ.get('PROBE', 'false').lower() == 'true'
HERE = os.path.dirname(os.path.abspath(__file__))
SCHED = os.path.join(HERE, '..', 'data', 'schedule.json')

def send(content, msgtype='markdown'):
    body = json.dumps({'msgtype': msgtype, msgtype: {'content': content}}).encode('utf-8')
    req = urllib.request.Request(WEBHOOK, data=body, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        print('webhook:', r.status, r.read().decode(), flush=True)

def send_image(path):
    import base64, hashlib
    d = open(path, 'rb').read()
    body = json.dumps({'msgtype': 'image', 'image': {'base64': base64.b64encode(d).decode(), 'md5': hashlib.md5(d).hexdigest()}}).encode('utf-8')
    req = urllib.request.Request(WEBHOOK, data=body, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as r:
        print('webhook img:', r.status, r.read().decode(), flush=True)

if PROBE:
    send('【年轮·通道自检】云端推送链路测试，本条为自检消息，请忽略。')
    sys.exit(0)

today = datetime.now(timezone(timedelta(hours=8))).strftime('%Y-%m-%d')
s = json.load(open(SCHED, encoding='utf-8'))
hit = next((d for d in s['days'] if d['date'] == today), None)
if not hit:
    print('NO_DATA', today, flush=True); sys.exit(0)
n = int(hit['day'])
# 幂等：当天已有成功/进行中的 daily-push 运行则跳过，防止云端定时与本地触发重复发
GH = os.environ.get('GH_TOKEN', '')
if GH and not PROBE:
    try:
        repo = os.environ.get('GITHUB_REPOSITORY', 'sunlee2/gongdu-poster')
        req = urllib.request.Request('https://api.github.com/repos/' + repo + '/actions/runs?per_page=30',
                                     headers={'Authorization': 'token ' + GH, 'User-Agent': 'gongdu', 'Accept': 'application/vnd.github+json'})
        runs = json.load(urllib.request.urlopen(req, timeout=30)).get('workflow_runs', [])
        today = datetime.now(timezone(timedelta(hours=8))).strftime('%Y-%m-%d')
        self_run = os.environ.get('GITHUB_RUN_ID', '')
        for r in runs:
            if r.get('name') != 'daily-push':
                continue
            if str(r.get('id')) == self_run:
                continue  # 排除当前运行自身，否则会误判「今日已推」而跳过（12-14 Day06 漏发教训）
            try:
                d = (datetime.fromisoformat(r.get('created_at', '').replace('Z', '+00:00')) + timedelta(hours=8)).strftime('%Y-%m-%d')
            except Exception:
                continue
            if d == today and (r.get('conclusion') == 'success' or r.get('status') in ('in_progress', 'queued')):
                print('ALREADY_PUSHED_TODAY', r['id'], r.get('event'), flush=True)
                sys.exit(0)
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
link = _base + '?v=' + str(int(datetime.now(timezone(timedelta(hours=8))).timestamp()))
content = (f"🌙 晚间共读 · 《第二座山》\n"
           f"👀{hit.get('intro', '')}\n"
           f"🎧 [点击收听“{hit.get('badge', hit['chapter'])}”第{n}天共读]({link})\n"
           f"📜听完后在本群分享你的“心得漫步”吧~（次日19:00前）\n"
           f"💪每日一学 成长在日常")
send(content)
