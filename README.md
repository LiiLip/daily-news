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
