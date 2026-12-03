# 每日新闻简报

每天早上自动抓取两个新闻源，生成手机端阅读的 HTML 简报。

## 内容结构

- **国际新闻（20 条）**：来源 [Spyglass 国际望远镜](https://spyglassnews.com/zh)，按地区分组轮转挑选——亚洲 8 条、欧洲 6 条、北美 5 条、其他 1 条，避免单一国家占据过多版面。
- **AI 日报（20 条）**：来源 [AI观潮](https://aiguanchao.com) 当日早报，带栏目标签与来源。
- **热门事件**：48 小时内多家媒体同时报道的事件，按报道家数排序。

## 运行时间

每天北京时间 08:20（UTC 00:20）由 GitHub Actions 自动运行，GitHub 平台排队可能延迟 5–15 分钟。

## 访问

- 每日简报：https://liilip.github.io/daily-news/
- 实时快讯：https://liilip.github.io/daily-news/live/
- 历史归档：`public/YYYY-MM-DD.html`

## 快讯站（每 2 小时）

除了每天早上的 20+20 条简报，另有一条轻量快讯线，跟进源站每 2 小时的滚动更新：

- **频率**：北京时间 08:10 / 10:10 / … / 次日 06:10，每 2 小时重建一次页面
- **内容**：AI Agent Space 最新 160 条，按小时分组的时间线，带分类、来源、时间与摘要
- **增量标记**：对比上一次的 URL 清单（`public/live-seen.json`），本轮新增的条目加 `NEW` 与左侧红竖线
- **推送**：只在**有新增**且处于 **08:00–22:00** 时推企业微信，每条一行「时间 + 分类 + 标题」，最多 12 条；夜里只更新页面不打扰
- **幂等**：页面里的时间全部取自新闻时间而非运行时间，无新增时生成的 HTML 与上次完全一致，不产生空提交

## 添加到手机主屏幕

页面已配置为可安装的 Web App（manifest + Service Worker），安装后全屏打开、无地址栏，图标为暗红底白「报」字。

- **iPhone**：用 Safari 打开链接 → 底部「分享」→「添加到主屏幕」
- **Android**：用 Chrome 打开链接 → 右上角菜单 →「添加到主屏幕」或「安装应用」
- 微信内置浏览器不支持添加快捷方式，需先「在浏览器打开」

Service Worker 采用网络优先策略：在线时始终取最新一期，离线时回退到上次成功缓存的内容。

## 推送到企业微信

每天页面生成后，`scripts/notify_wechat.py` 会从当天页面里提取要闻，通过群机器人 Webhook 推送到企业微信群：

- **内容**：国际要闻 5 条 + AI 日报 5 条 + 热门事件 3 条，每条含一句摘要，末尾附完整简报链接
- **长度控制**：企业微信 markdown 上限 4096 字节，脚本生成后用 4000 字节兜底截断
- **配置**：仓库 Settings → Secrets → `WEWORK_WEBHOOK`，填群机器人的完整地址
- **失败处理**：推送失败只打印日志，不阻断页面发布

更换接收群：给新群加机器人，替换 `WEWORK_WEBHOOK` 的值即可。

## 本地运行

```bash
pip install -r requirements.txt

# 每日简报
python scripts/fetch_news.py /tmp/news.json
NEWS_OUT_DIR=public python scripts/gen_html.py /tmp/news.json

# 快讯
python scripts/fetch_live.py /tmp/live.json
NEWS_OUT_DIR=public python scripts/gen_live.py /tmp/live.json
python scripts/notify_live.py public/live/_new.json   # 需 WEWORK_WEBHOOK
```

## 说明

- 原文为繁体，统一转为简体，台湾译名替换为大陆常用说法（辉达→英伟达、川普→特朗普等）。
- 若检出英文条目，会在生成前标注，需人工/模型翻译后再出页面。
- 两组新闻重复报道同一事件时，AI 日报部分照常列出并标注「重复」，不占 20 条名额。

## 源站停更时的兜底

AI观潮的早报偶发「已标记发布但内容为 0 条」（例如 2026-12-03 早报、12-02 晚报），此时：

1. 抓取脚本校验期次日期，空壳期次直接跳过，不再把旧期次当成功；
2. 当日早报为空时自动切换到备用源 **AI Agent Space**（`https://aiagentspace.cc/news/`，每 2 小时聚合国际媒体，自带中文标题与摘要），优先取 Technology 分类，并用 AI 关键词补齐 20 条；同一事件最多 3 条，避免整屏都是英伟达听证；
3. 页头提示条、AI 区块标题、企业微信推送三处都会注明「今日用了备用源」，不会冒充 AI观潮内容；
4. 源站恢复后自动切回，无需人工干预。

热门事件目前只有 AI观潮一个源，若该榜单未滚动，页面会标注「截至 X 月 X 日 X:XX」，仍照常展示。
