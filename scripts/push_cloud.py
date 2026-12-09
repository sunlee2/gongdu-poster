# -*- coding: utf-8 -*-
"""云端每日推送（GitHub Actions 用）：markdown 可点击链接 + 内网 H5"""
import os, json, sys, urllib.request
from datetime import datetime, timezone, timedelta

WEBHOOK = os.environ.get('WECOM_WEBHOOK', '')
PROBE = os.environ.get('PROBE', 'false').lower() == 'true'
HERE = os.path.dirname(os.path.abspath(__file__))
SCHED = os.path.join(HERE, '..', 'data', 'schedule.json')

def send(content):
    body = json.dumps({'msgtype': 'markdown', 'markdown': {'content': content}}).encode('utf-8')
    req = urllib.request.Request(WEBHOOK, data=body, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        print('webhook:', r.status, r.read().decode(), flush=True)

if PROBE:
    send('【年轮·通道自检】云端推送链路测试，本条为自检消息，请忽略。')
    sys.exit(0)

today = datetime.now(timezone(timedelta(hours=8))).strftime('%Y-%m-%d')
s = json.load(open(SCHED, encoding='utf-8'))
hit = next((d for d in s['days'] if d['date'] == today), None)
if not hit:
    print('NO_DATA', today, flush=True); sys.exit(0)
n = int(hit['day'])
content = (f"🌙 晚间共读 · 《第二座山》\n"
           f"👀{hit.get('intro', '')}\n"
           f"🎧 [点击收听“{hit.get('badge', hit['chapter'])}”第{n}天共读]({hit['link']})\n"
           f"📜听完后在本群分享你的“心得漫步”吧~（次日19:00前）\n"
           f"💪每日一学 成长在日常")
send(content)
