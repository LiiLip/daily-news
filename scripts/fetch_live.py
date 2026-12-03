#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""快讯抓取：AI Agent Space（每 2 小时聚合一次）→ /tmp/live.json

与 fetch_news.py 的区别：不做 20 条配额挑选，按发布时间取最新一批，
保留完整时间戳，供「快讯站」按小时分段展示、并按 URL 做增量判定。
"""
import json, re, sys, datetime
from fetch_news import get, strip_tags, zh

TZ = datetime.timezone(datetime.timedelta(hours=8))

AI_KW = re.compile(
    r"\bAI\b|人工智能|大模型|智能体|算力|芯片|半导体|英伟达|OpenAI|Anthropic|"
    r"ChatGPT|Claude|Gemini|数据中心|机器学习|算法|机器人|自动驾驶|量子计算|"
    r"微软|谷歌|Meta|亚马逊|特斯拉|苹果", re.I)

CAT_CN = {
    "Top": "要闻", "Technology": "科技", "Business": "商业", "Markets": "市场",
    "World": "国际", "China": "中国", "Russia": "俄罗斯", "Politics": "政治",
    "Asia": "亚洲", "Analysis": "分析", "Europe": "欧洲", "US": "美国",
}

# 源站标题是中文，但会保留英文公司名；统一成大陆常见译名
BRANDS = [
    ("Nvidia", "英伟达"), ("NVIDIA", "英伟达"), ("Microsoft", "微软"),
    ("Google", "谷歌"), ("Amazon", "亚马逊"), ("Tesla", "特斯拉"),
    ("Apple", "苹果"), ("Samsung", "三星"), ("TSMC", "台积电"),
]


def tr(s):
    for a, b in BRANDS:
        # 连同两侧空格一起替换，避免出现「尽管有 英伟达 的支持」
        s = re.sub(r"\s*%s\s*" % re.escape(a), b, s)
    return s


def parse_articles(page):
    arts = re.findall(r'<article class="news-card".*?</article>', page, re.S)
    rows, seen = [], set()
    for a in arts:
        m = re.search(r'<h3><a[^>]+href="([^"]+)"[^>]*>(.*?)</a></h3>', a, re.S)
        if not m:
            continue
        url = m.group(1)
        title = strip_tags(m.group(2))
        # 聚合源常在标题末尾带「 - 路透中文网」，去掉以免与来源字段重复
        title = re.sub(r"\s+-\s+[^-—]{2,12}$", "", title).strip()
        pm = re.search(r"<p>(.*?)</p>", a, re.S)
        summary = strip_tags(pm.group(1)) if pm else ""
        summary = re.sub(r"(?:[.．]{2,}|…+)\s*$", "", summary).strip()
        if not title or url in seen:
            continue
        seen.add(url)
        # 部分条目只有「打开原文查看详情。」，没有信息量
        if len(summary) < 25:
            continue
        cat = re.search(r'data-category="([^"]*)"', a)
        src = re.search(r'data-source="([^"]*)"', a)
        tm = re.search(r'(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}) UTC', a)
        iso, local = "", ""
        if tm:
            iso = "%s %s" % (tm.group(1), tm.group(2))
            try:
                u = datetime.datetime.strptime(iso, "%Y-%m-%d %H:%M")
                local = (u + datetime.timedelta(hours=8)).strftime("%Y-%m-%d %H:%M")
            except Exception:
                local = ""
        section = (cat.group(1) if cat else "News").strip()
        rows.append({
            "title": tr(zh(title)),
            "summary": tr(zh(summary)),
            "section": CAT_CN.get(section, section),
            "raw_section": section,
            "source": src.group(1) if src else "AI Agent Space",
            "utc": iso,
            "time": local,                      # 北京时间 2026-12-03 11:27
            "url": url,
            "hot": section in ("Top", "Technology") or bool(AI_KW.search(title)),
        })
    return rows


def main():
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 160
    page = get("https://aiagentspace.cc/news/")
    rows = parse_articles(page)
    # 有时间戳的按时间倒序；无时间戳的排最后（源站偶尔有缺字段的条目）
    rows.sort(key=lambda x: x["time"] or "0000-00-00 00:00", reverse=True)
    rows = rows[:limit]

    out = {
        "fetched_at": datetime.datetime.now(TZ).strftime("%Y-%m-%d %H:%M"),
        "count": len(rows),
        "items": rows,
    }
    # 条数过少说明源站改版或临时故障：先退出，不要写文件，
    # 否则工作流会拿空数据覆盖已发布页面
    if len(rows) < 20:
        print("ERROR: 有效条目仅 %d 条，疑似源站异常" % len(rows), file=sys.stderr)
        sys.exit(1)

    dst = sys.argv[1] if len(sys.argv) > 1 else "/tmp/live.json"
    open(dst, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    latest = rows[0]["time"] if rows else "-"
    print("saved %s | items=%d latest=%s" % (dst, len(rows), latest))


if __name__ == "__main__":
    main()
