#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 fetch_news.py 的结果渲染成手机友好的新闻页 HTML。"""
import json, os, re, sys, datetime, html
import jieba
from fetch_news import zh

jieba.setLogLevel(60)
TZ = datetime.timezone(datetime.timedelta(hours=8))

STOP = set("""
的 了 与 在 将 对 为 和 是 于 也 等 中 上 后 前 称 说 宣布 报道 表示 最新 消息 计划 通过 发布
全球 世界 国际 美国 中国 俄罗斯 记者 今年 明年 首次 以来 一个 两个 我们 他们 可能 已经 正在
""".split())


def kws(t):
    return {w for w in jieba.cut(zh(t)) if len(w) >= 2 and w not in STOP and not w.isdigit()}


def match_score(a, b):
    A, B = kws(a), kws(b)
    if not A or not B:
        return 0.0
    inter = len(A & B)
    return 0.0 if inter < 2 else inter / min(len(A), len(B))


def esc(s):
    return html.escape(s or "", quote=False)


REGION_ORDER = ["亚洲", "欧洲", "北美", "其他"]
COUNTRY_ORDER = ["中国", "台湾", "日本", "韩国", "朝鲜", "印度", "东南亚", "巴基斯坦", "中亚", "中东",
                 "俄罗斯", "乌克兰", "英国", "德国", "法国", "意大利", "西班牙", "北欧",
                 "波罗的海", "中东欧", "欧盟机构", "美国", "加拿大", "墨西哥",
                 "非洲", "拉美", "大洋洲", "国际"]
REGION_NOTE = {
    "亚洲": "东亚 · 东南亚 · 南亚 · 中东",
    "欧洲": "含俄乌局势",
    "北美": "美国 · 加拿大",
    "其他": "非洲 · 拉美 · 大洋洲",
}

CSS = """
:root{
  --paper:#f5f4f1; --card:#fff; --ink:#1a1a1a; --ink2:#4a4a4a; --ink3:#8a8580;
  --line:#e2ded8; --accent:#9c3b2e; --accent-soft:#f3e9e6;
}
*{box-sizing:border-box;-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);
  padding-top:env(safe-area-inset-top);padding-bottom:env(safe-area-inset-bottom);
  font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Noto Sans SC","Microsoft YaHei",sans-serif;
  font-size:16px;line-height:1.78;letter-spacing:.01em}
.wrap{max-width:700px;margin:0 auto;padding:0 16px calc(64px + env(safe-area-inset-bottom,0px))}
a{color:inherit;text-decoration:none}

/* 报头 */
.masthead{padding:30px 0 18px;border-bottom:2px solid var(--ink);text-align:center}
.kicker{font-size:11px;letter-spacing:.34em;color:var(--accent);text-transform:uppercase;margin-bottom:10px}
.masthead h1{margin:0;font-family:"Songti SC","Noto Serif SC",Georgia,serif;
  font-size:30px;line-height:1.25;font-weight:700;letter-spacing:.04em}
.masthead .date-line{margin-top:10px;font-size:13px;color:var(--ink3);letter-spacing:.06em}
.masthead .stat{margin-top:14px;display:flex;justify-content:center;gap:22px;font-size:12px;color:var(--ink3)}
.masthead .stat b{display:block;font-size:17px;color:var(--ink);font-weight:600;font-family:Georgia,serif}
.feed-link{display:inline-block;margin-top:12px;font-size:11.5px;color:var(--accent);
  border:1px solid #dcc9c4;border-radius:12px;padding:3px 11px;letter-spacing:.04em}

/* 导航 */
.tabs{position:sticky;top:env(safe-area-inset-top,0px);z-index:20;display:flex;background:rgba(245,244,241,.94);
  backdrop-filter:saturate(180%) blur(12px);border-bottom:1px solid var(--line);
  margin:0 0 6px;padding:0}
.tabs a{flex:1;text-align:center;padding:13px 0 11px;font-size:13.5px;color:var(--ink3);border-bottom:2px solid transparent}
.tabs a:active{color:var(--ink)}
.tabs span{display:block;font-size:10px;letter-spacing:.12em;margin-top:1px;color:#b3ada6}

/* 区块标题 */
.sec{padding-top:26px;scroll-margin-top:64px}
.sec-head{display:flex;align-items:baseline;justify-content:space-between;
  border-bottom:1px solid var(--ink);padding-bottom:8px;margin-bottom:18px}
.sec-head h2{margin:0;font-family:"Songti SC","Noto Serif SC",Georgia,serif;
  font-size:21px;font-weight:700;letter-spacing:.02em}
.sec-head em{font-style:normal;font-size:11.5px;color:var(--ink3);letter-spacing:.08em}
.sec-desc{font-size:12.5px;color:var(--ink3);margin:-8px 0 18px;line-height:1.6}

/* 地区小标题 */
.region{margin-top:22px}
.region h3{margin:0 0 12px;font-size:13px;letter-spacing:.18em;color:var(--accent);
  font-weight:600;display:flex;align-items:center;gap:10px}
.region h3:after{content:"";flex:1;height:1px;background:var(--line)}
.region h3 small{letter-spacing:0;color:var(--ink3);font-weight:400;font-size:11px}

/* 新闻卡 */
article.news{background:var(--card);border:1px solid var(--line);border-radius:3px;
  padding:18px 17px 15px;margin-bottom:13px}
.tagline{display:flex;align-items:center;gap:8px;margin-bottom:9px}
.tag{font-size:11px;letter-spacing:.1em;color:var(--accent);background:var(--accent-soft);
  padding:2.5px 7px;border-radius:2px}
.idx{font-family:Georgia,serif;font-size:12px;color:#c3bcb4}
article.news h4{margin:0 0 9px;font-size:18.5px;line-height:1.5;font-weight:600;letter-spacing:.01em}
article.news p{margin:0;color:var(--ink2);font-size:15px;line-height:1.8}
.why{margin-top:11px;padding:9px 0 9px 12px;border-left:2px solid var(--accent);
  font-size:13.5px;color:var(--ink2);background:linear-gradient(90deg,rgba(156,59,46,.04),transparent 70%)}
.why b{color:var(--accent);font-weight:600;letter-spacing:.04em;margin-right:6px}
.src{margin-top:11px;font-size:11.5px;color:var(--ink3);letter-spacing:.03em}

/* 热门事件 */
.ev{display:flex;gap:13px;padding:15px 0;border-bottom:1px solid var(--line)}
.ev:last-child{border-bottom:none}
.ev .rank{font-family:Georgia,serif;font-size:19px;color:#d6cfc7;width:24px;flex:none;
  line-height:1.3;font-weight:700}
.ev .body{min-width:0;flex:1}
.ev h4{margin:0 0 7px;font-size:16.5px;line-height:1.55;font-weight:600}
.ev p{margin:0;font-size:13.5px;color:var(--ink2);line-height:1.75;
  display:-webkit-box;-webkit-line-clamp:4;-webkit-box-orient:vertical;overflow:hidden}
.ev .meta{margin-top:8px;font-size:11.5px;color:var(--ink3);display:flex;gap:10px;flex-wrap:wrap}
.heat{color:var(--accent);font-weight:600}

/* 日报条目 */
.ai-item{padding:15px 0;border-bottom:1px solid var(--line)}
.ai-item:last-child{border-bottom:none}
.ai-item .tagline{margin-bottom:6px}
.ai-item h4{margin:0 0 7px;font-size:16.5px;line-height:1.55;font-weight:600}
.ai-item p{margin:0;font-size:14px;color:var(--ink2);line-height:1.78}
.stale{margin:18px 0 0;padding:11px 13px;background:#f6efe2;border:1px solid #e6d8c0;
  border-left:3px solid #b08341;border-radius:2px;font-size:12.5px;line-height:1.7;color:#6b5433}
.stale b{color:#8a5a1e;font-weight:600}
.stale div+div{margin-top:4px}
.dup{font-size:11px;color:#8a8580;border:1px solid var(--line);padding:1px 5px;border-radius:2px;margin-left:6px}

/* 页脚 */
.totop{opacity:0;pointer-events:none;transition:opacity .25s;position:fixed;right:16px;
  bottom:calc(22px + env(safe-area-inset-bottom,0px));width:40px;height:40px;border-radius:50%;
  background:rgba(26,26,26,.82);color:#fff;display:flex;align-items:center;justify-content:center;
  font-size:15px;box-shadow:0 4px 14px rgba(0,0,0,.18);z-index:30;backdrop-filter:blur(6px)}
.totop.show{opacity:1;pointer-events:auto}
footer{margin-top:36px;padding-top:18px;border-top:1px solid var(--line);
  font-size:11.5px;color:var(--ink3);line-height:1.9;text-align:center}
footer a{color:var(--ink3);text-decoration:underline;text-underline-offset:2px}
.note{background:#efece7;border-radius:3px;padding:12px 14px;font-size:12.5px;color:var(--ink2);
  margin:16px 0 0;line-height:1.75}
@media (max-width:400px){
  .masthead h1{font-size:25px}
  article.news h4{font-size:17px}
  body{font-size:15.5px}
}
"""


def build(data):
    now = datetime.datetime.now(TZ)
    date_cn = "%d月%d日" % (now.month, now.day)
    weekday = "一二三四五六日"[now.weekday()]
    intl = data.get("intl") or []
    daily = data.get("hot_daily") or {}
    items = (daily.get("items") or [])[:20]
    events = data.get("events") or []
    meta = daily.get("meta") or {}
    edition = {"morning": "早报", "evening": "晚报"}.get(meta.get("edition"), "日报")
    ed_date = meta.get("date", now.strftime("%Y-%m-%d"))
    def md_cn(d):
        try:
            m, dd = d.split("-")[1:3]
            return "%d月%d日" % (int(m), int(dd))
        except Exception:
            return d

    fb = bool(daily.get("fallback"))
    fb_src = daily.get("fallback_source") or ""
    ed_is_today = daily.get("is_today")
    if ed_is_today is None:
        ed_is_today = (ed_date == now.strftime("%Y-%m-%d"))
    stale_days = daily.get("stale_days") or 0
    ev_latest = data.get("events_latest") or ""
    ev_is_today = bool(ev_latest) and ev_latest.startswith("%d/%d" % (now.month, now.day))
    ev_fallback = bool(data.get("events_fallback"))

    # 重复判定：AI 日报条目 vs 国际 20 条
    dups = {}
    for it in items:
        best = 0.0
        for x in intl:
            best = max(best, match_score(it["title"], x["title"]))
        if best >= 0.30:
            dups[id(it)] = True

    H = []
    A = H.append
    A('<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">')
    A('<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">')
    A('<meta name="theme-color" content="#9c3b2e">')
    A('<link rel="manifest" href="manifest.json">')
    A('<link rel="apple-touch-icon" href="icon-180.png">')
    A('<meta name="apple-mobile-web-app-capable" content="yes">')
    A('<meta name="mobile-web-app-capable" content="yes">')
    A('<meta name="apple-mobile-web-app-status-bar-style" content="default">')
    A('<meta name="apple-mobile-web-app-title" content="简报">')
    A("<title>每日新闻 · %s</title>" % date_cn)
    A("<style>%s</style></head><body><div class='wrap'>" % CSS)

    # 报头
    A("<header class='masthead'>")
    A("<div class='kicker'>Daily Brief</div>")
    A("<h1>%s · 周%s</h1>" % (date_cn, weekday))
    A("<div class='date-line'>国际新闻 × AI 观潮日报</div>")
    A("<a class='feed-link' href='live/'>实时快讯 · 每 2 小时更新 →</a>")
    A("<div class='stat'><div><b>%d</b>国际</div><div><b>%d</b>AI 日报</div><div><b>%d</b>热门事件</div></div>" % (
        len(intl), len(items), len(events)))
    A("</header>")

    # 数据新鲜度提示：源站未更新时明确告知，避免读者误以为是今天的内容
    warns = []
    if fb and items:
        warns.append("<div><b>今天的 AI 日报用了备用源</b>：AI观潮今日（%s）早报已标记发布但内容为空，"
                     "自动改用 %s 的当日 AI 新闻补齐 %d 条，均带正文摘要与时间。</div>" % (
                         now.strftime("%-m月%-d日"), fb_src, len(items)))
    if items and not ed_is_today:
        warns.append("<div><b>AI 日报用的是 %s%s</b>：AI观潮今日（%s）%s已标记发布但内容为空，"
                     "只能取到 %d 天前的期次，不是今天的新内容。</div>" % (
                         md_cn(ed_date), edition, now.strftime("%-m月%-d日"), "早报",
                         max(stale_days, 1)))
    if events and ev_fallback:
        warns.append("<div><b>热门事件改用备用源</b>：AI观潮的榜单已停止更新，"
                     "以下取 AI Agent Space 的今日要闻，按发布时间排列。</div>")
    elif events and not ev_is_today:
        warns.append("<div><b>热门事件榜单未滚动</b>：源站最新一条仍是 %s，此后没有新增报道，"
                     "所以与上一期相同。</div>" % (ev_latest or "更早"))
    if warns:
        A("<div class='stale'>%s</div>" % "".join(warns))

    # 导航
    A("<nav class='tabs'>")
    A("<a href='#intl'>国际<span>WORLD</span></a>")
    A("<a href='#ai'>AI 日报<span>DIGEST</span></a>")
    A("<a href='#events'>热门事件<span>TRENDING</span></a>")
    A("</nav>")

    # 国际新闻
    A("<section class='sec' id='intl'>")
    A("<div class='sec-head'><h2>国际新闻</h2><em>SPYGLASS · 五分钟看世界</em></div>")
    A("<div class='sec-desc'>按地区覆盖：亚洲主要国家、欧洲（含俄乌）、北美，共 %d 条。</div>" % len(intl))
    n = 0
    for region in REGION_ORDER:
        group = [x for x in intl if x["region"] == region]
        if not group:
            continue
        countries = []
        for x in group:
            if x["country"] not in countries:
                countries.append(x["country"])
        # 与卡片顺序保持一致
        A("<div class='region'><h3>%s <small>%s</small></h3>" % (
            region, " · ".join(countries) if countries else REGION_NOTE.get(region, "")))
        for x in group:
            n += 1
            A("<article class='news'>")
            A("<div class='tagline'><span class='tag'>%s</span><span class='idx'>%02d</span></div>" % (
                esc(x["country"]), n))
            A("<h4>%s</h4>" % esc(zh(x["title"])))
            if x.get("body"):
                A("<p>%s</p>" % esc(zh(x["body"])))
            if x.get("why"):
                A("<div class='why'><b>为什么重要</b> %s</div>" % esc(zh(x["why"])))
            srcs = [s for s in (x.get("sources") or []) if s][:3]
            if srcs:
                A("<div class='src'>来源：%s%s</div>" % (
                    esc("、".join(srcs)), " 等" if len(srcs) >= 3 else ""))
            A("</article>")
        A("</div>")
    A("</section>")

    # AI 日报
    A("<section class='sec' id='ai'>")
    if fb:
        ai_title = "AI 日报 · %s" % fb_src
    elif ed_is_today:
        ai_title = "AI 观潮 · 今日%s" % edition
    else:
        ai_title = "AI 观潮 · %s%s" % (md_cn(ed_date), edition)
    A("<div class='sec-head'><h2>%s</h2><em>%s</em></div>" % (
        ai_title, ed_date.replace("-", "/")))
    if fb:
        A("<div class='sec-desc'>AI观潮当日早报为空，改用备用源 %s，共 %d 条当日 AI 新闻；"
          "与上面国际新闻同一事件的标「重复」，不占 20 条名额。</div>" % (fb_src, len(items)))
    elif ed_is_today:
        A("<div class='sec-desc'>当天%s共 %d 条，按站点分栏整理；与上面国际新闻同一事件的标「重复」，不占 20 条名额。</div>" % (
            edition, len(items)))
    else:
        A("<div class='sec-desc'>今日源站未生成内容，以下为 %s 的%s，共 %d 条。<b>不是今天的新内容。</b></div>" % (
            ed_date.replace("-", "/"), edition, len(items)))
    if not items:
        A("<div class='note'>今日日报暂未抓取成功，稍后可刷新页面查看。</div>")
    for i, it in enumerate(items, 1):
        A("<div class='ai-item'>")
        tag = it.get("section") or "AI 资讯"
        mark = "<span class='dup'>重复</span>" if dups.get(id(it)) else ""
        A("<div class='tagline'><span class='tag'>%s</span><span class='idx'>%02d</span>%s</div>" % (
            esc(tag), i, mark))
        A("<h4>%s</h4>" % esc(zh(it["title"])))
        if it.get("summary"):
            A("<p>%s</p>" % esc(zh(it["summary"])))
        if it.get("source"):
            extra = (" · " + esc(it["time"])) if it.get("time") else ""
            A("<div class='src'>来源：%s%s</div>" % (esc(it["source"]), extra))
        A("</div>")
    A("</section>")

    # 热门事件
    A("<section class='sec' id='events'>")
    A("<div class='sec-head'><h2>热门事件</h2><em>%s</em></div>" % (
        "AI Agent Space · 要闻" if ev_fallback else
        ("48H · 多源追踪" if ev_is_today else "截至 %s" % (ev_latest or "—"))))
    A("<div class='sec-desc'>%s</div>" % (
        "AI观潮榜单停更，以下取 AI Agent Space 的今日要闻，按发布时间排列。"
        if ev_fallback else
        ("最近 48 小时被多家媒体同时报道的大事，按热度排序。"
         if ev_is_today else
         "源站榜单自 %s 后无新增，以下条目与上一期相同；有新事件入库后会自动更新。" % (ev_latest or "更早"))))
    if not events:
        A("<div class='note'>暂未抓取到热门事件。</div>")
    for i, ev in enumerate(events, 1):
        A("<div class='ev'><div class='rank'>%02d</div><div class='body'>" % i)
        A("<h4>%s</h4>" % esc(zh(ev["title"])))
        if ev.get("summary"):
            A("<p>%s</p>" % esc(zh(ev["summary"])))
        bits = []
        if ev.get("reports"):
            bits.append("<span class='heat'>%d 家报道</span>" % ev["reports"])
        if ev.get("source"):
            bits.append("<span>%s</span>" % esc(ev["source"][:28]))
        if ev.get("time"):
            bits.append("<span>%s</span>" % esc(ev["time"]))
        A("<div class='meta'>%s</div>" % "".join(bits))
        A("</div></div>")
    A("</section>")

    A("<footer>")
    A("数据来源：Spyglass 国际望远镜 · AI观潮 · 生成于 %s<br>" % now.strftime("%Y-%m-%d %H:%M"))
    A("英文内容已自动译为中文；报道以原站为准。")
    A("</footer>")
    A("<a class='totop' href='#' aria-label='回到顶部'>↑</a>")
    A("<script>window.addEventListener('scroll',function(){document.querySelector('.totop').classList.toggle('show',window.scrollY>600)},{passive:true});</script>")
    A("<script>if('serviceWorker' in navigator){window.addEventListener('load',function(){navigator.serviceWorker.register('sw.js').catch(function(){})})}</script>")
    A("</div></body></html>")
    return "\n".join(H)


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "/tmp/news.json"
    data = json.load(open(src, encoding="utf-8"))
    out_dir = os.environ.get("NEWS_OUT_DIR", "/workspace/news-digest")
    os.makedirs(out_dir, exist_ok=True)
    now = datetime.datetime.now(TZ)
    day = now.strftime("%Y-%m-%d")
    doc = build(data)
    out = os.path.join(out_dir, day + ".html")
    open(out, "w", encoding="utf-8").write(doc)
    # 站点首页固定为最新一期
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(doc)
    print(json.dumps({"file": out, "bytes": len(doc.encode("utf-8")),
                      "intl": len(data.get("intl") or []),
                      "ai": len(((data.get("hot_daily") or {}).get("items") or [])[:20]),
                      "events": len(data.get("events") or [])}, ensure_ascii=False))


if __name__ == "__main__":
    main()
