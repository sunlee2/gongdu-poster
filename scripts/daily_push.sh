#!/usr/bin/env bash
# 每日 19:00（北京时间）推送当日共读海报链接到企微群机器人
# 依赖 GitHub Actions 云端运行，与本机开关机无关
set -euo pipefail
: "${WECOM_WEBHOOK:?请先在仓库 Settings>Secrets 配置 WECOM_WEBHOOK}"

TODAY=$(TZ=Asia/Shanghai date +%F)

# 启动日（2026-12-08）：第一条先推共读启动图，再推当日海报文案
if [ "$TODAY" = "2026-12-08" ]; then
  python3 - <<'PY'
import base64, hashlib, json
b = open('kickoff.png', 'rb').read()
json.dump({'msgtype': 'image',
           'image': {'base64': base64.b64encode(b).decode(), 'md5': hashlib.md5(b).hexdigest()}},
          open('payload_img.json', 'w'))
PY
  r=$(curl -sS -X POST "$WECOM_WEBHOOK" -H 'Content-Type: application/json' --data-binary @payload_img.json)
  echo "kickoff image: $r"
fi

python3 - "$TODAY" <<'PY'
import json, sys
today = sys.argv[1]
data = json.load(open('data/schedule.json', encoding='utf-8'))
site = data['site'].rstrip('/')
entry = next((d for d in data['days'] if d['date'] == today), None)
if entry:
    url = site + '/' + data['poster_path'].format(day=entry['day'])
    content = ('【西安公司高绩效教练·导师成长营4期 共读计划】\n'
               f"📖 《第二座山》Day {int(entry['day'])} · {entry['chapter']}\n"
               f'🎧 今日海报与音频：{url}\n'
               f"✍️ 写下你的心得：{data['forms']['ganxiang']}\n"
               f"💎 留下今日金句：{data['forms']['jinju']}")
else:
    content = '【共读计划】今天不是排期共读日，主页：' + site + '/index.html'
json.dump({'msgtype': 'text', 'text': {'content': content}},
          open('payload.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('payload for', today)
PY

resp=$(curl -sS -X POST "$WECOM_WEBHOOK" -H 'Content-Type: application/json' --data-binary @payload.json)
echo "wecom response: $resp"
echo "$resp" | grep -q '"errcode":0' || exit 1
