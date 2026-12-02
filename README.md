# 每日新闻简报

每天早上自动抓取两个新闻源，生成手机端阅读的 HTML 简报。

## 内容结构

- **国际新闻（20 条）**：来源 [Spyglass 国际望远镜](https://spyglassnews.com/zh)，按地区分组轮转挑选——亚洲 8 条、欧洲 6 条、北美 5 条、其他 1 条，避免单一国家占据过多版面。
- **AI 日报（20 条）**：来源 [AI观潮](https://aiguanchao.com) 当日早报，带栏目标签与来源。
- **热门事件**：48 小时内多家媒体同时报道的事件，按报道家数排序。

## 运行时间

每天北京时间 08:20（UTC 00:20）由 GitHub Actions 自动运行，GitHub 平台排队可能延迟 5–15 分钟。

## 访问

- 最新一期：https://liilip.github.io/daily-news/
- 历史归档：`public/YYYY-MM-DD.html`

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
python scripts/fetch_news.py /tmp/news.json
NEWS_OUT_DIR=public python scripts/gen_html.py /tmp/news.json
```

## 说明

- 原文为繁体，统一转为简体，台湾译名替换为大陆常用说法（辉达→英伟达、川普→特朗普等）。
- 若检出英文条目，会在生成前标注，需人工/模型翻译后再出页面。
- 两组新闻重复报道同一事件时，AI 日报部分照常列出并标注「重复」，不占 20 条名额。
