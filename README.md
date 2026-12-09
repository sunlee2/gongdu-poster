# 第二座山 · 共读计划站点（西安公司导师成长营4期）

静态海报站 + GitHub Actions 每日推送。

- `index.html`：按日期自动跳转到当日海报（排期 2026-12-08 ~ 2027-01-08，1月1日休）
- `dayNN.html`：每日海报（内嵌当日金句/章节，引用 `bgNN.png` 背景 + `dayNN.mp3` 音频，均在本目录）
- `.github/workflows/daily-push.yml`：每天 19:00（北京时间）向企微群机器人推送当日海报与表单链接
- `data/schedule.json`：31 天排期与表单链接（改文案/链接只需编辑此文件）
- `scripts/daily_push.sh`：推送脚本（需配置仓库 Secret：`WECOM_WEBHOOK`）

新增一天素材 = 上传 `dayNN.html`、`bgNN.png`、`dayNN.mp3` 三个文件到仓库根目录即可。

落款：西安公司导师成长营4期·共读计划
