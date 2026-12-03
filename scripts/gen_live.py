#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 fetch_live.py 的结果渲染成「快讯」独立页面，并维护增量状态。

输出：
  public/live/index.html   快讯站首页（每 2 小时覆盖）
  public/live-seen.json    已收录条目（URL 列表，用于判断"本轮新增"）
  public/live/_new.json    本轮新增条目（供 notify_live.py 推送）
"""
import json, os, sys, datetime, html
from collections import OrderedDict

TZ = datetime.timezone(datetime.timedelta(hours=8))
WEEK = "一二三四五六日"

CAT_CLASS = {
    "要闻": "hot", "科技": "tech", "商业": "biz", "市场": "biz",
    "国际": "world", "中国": "cn", "俄罗斯": "world", "政治": "world",
    "亚洲": "world", "分析": "world", "欧洲": "world", "美国": "world",
}

CSS = """
:root{
  --paper:#f5f4f1; --card:#fff; --ink:#1a1a1a; --ink2:#4a4a4a; --ink3:#8a8580;
  --line:#e2ded8; --accent:#9c3b2e; --accent-soft:#f3e9e6; --live:#b3402f;
}
*{box-sizing:border-box;-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);
  padding-top:env(safe-area-inset-top);padding-bottom:env(safe-area-inset-bottom);
  font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Noto Sans SC","Microsoft YaHei",sans-serif;
  font-size:16px;line-height:1.75;letter-spacing:.01em}
.wrap{max-width:700px;margin:0 auto;padding:0 16px calc(56px + env(safe-area-inset-bottom,0px))}
a{color:inherit;text-decoration:none}

.masthead{padding:26px 0 16px;border-bottom:2px solid var(--ink);text-align:center}
.kicker{font-size:11px;letter-spacing:.32em;color:var(--accent);text-transform:uppercase;
  margin-bottom:9px;display:flex;align-items:center;justify-content:center;gap:7px}
.dot{width:6px;height:6px;border-radius:50%;background:var(--live);display:inline-block;
  box-shadow:0 0 0 0 rgba(179,64,47,.5);animation:pulse 2.4s infinite}
@keyframes pulse{0%{box-shadow:0 0 0 0 rgba(179,64,47,.45)}
  70%{box-shadow:0 0 0 7px rgba(179,64,47,0)}100%{box-shadow:0 0 0 0 rgba(179,64,47,0)}}
.masthead h1{margin:0;font-family:"Songti SC","Noto Serif SC",Georgia,serif;
  font-size:29px;line-height:1.25;font-weight:700;letter-spacing:.06em}
.masthead .date-line{margin-top:8px;font-size:12.5px;color:var(--ink3);letter-spacing:.04em}
.masthead .stat{margin-top:13px;display:flex;justify-content:center;gap:24px;font-size:11.5px;color:var(--ink3)}
.masthead .stat b{display:block;font-size:17px;color:var(--ink);font-weight:600;font-family:Georgia,serif}

.bar{position:sticky;top:env(safe-area-inset-top,0px);z-index:20;display:flex;align-items:center;
  gap:6px;background:rgba(245,244,241,.95);backdrop-filter:saturate(180%) blur(12px);
  border-bottom:1px solid var(--line);padding:9px 0;margin-bottom:2px}
.fbtn{flex:none;font-size:12.5px;padding:5px 12px;border:1px solid var(--line);border-radius:14px;
  background:transparent;color:var(--ink3);font-family:inherit;cursor:pointer}
.fbtn.on{background:var(--ink);border-color:var(--ink);color:#fff}
.bar .upd{margin-left:auto;font-size:11px;color:var(--ink3);letter-spacing:.02em}

.day{margin-top:22px}
.day-head{display:flex;align-items:baseline;gap:9px;border-bottom:1px solid var(--ink);padding-bottom:7px}
.day-head h2{margin:0;font-family:"Songti SC","Noto Serif SC",Georgia,serif;font-size:19px;font-weight:700}
.day-head span{font-size:11.5px;color:var(--ink3);letter-spacing:.06em}
.hour{margin-top:4px}
.hour h3{margin:16px 0 0;font-size:11px;letter-spacing:.16em;color:var(--accent);font-weight:600;
  display:flex;align-items:center;gap:9px}
.hour h3:after{content:"";flex:1;height:1px;background:var(--line)}

.it{display:flex;gap:11px;padding:13px 0;border-bottom:1px solid var(--line);position:relative}
.it:last-child{border-bottom:none}
.it .t{width:40px;flex:none;font-family:Georgia,serif;font-size:11.5px;color:#b3ada6;
  padding-top:3px;letter-spacing:.02em}
.it .c{flex:1;min-width:0}
.it .meta{display:flex;align-items:center;gap:6px;margin-bottom:4px;flex-wrap:wrap}
.cat{font-size:10.5px;letter-spacing:.08em;padding:1.5px 6px;border-radius:2px;
  background:#efece7;color:var(--ink2)}
.cat.hot{background:var(--accent-soft);color:var(--accent)}
.cat.tech{background:#e8eeee;color:#3c5c5c}
.cat.cn{background:#f0eae4;color:#7a5a3a}
.src{font-size:11px;color:var(--ink3)}
.new{font-size:9.5px;letter-spacing:.1em;color:#fff;background:var(--live);padding:1px 4px;border-radius:2px}
.it h4{margin:0;font-size:16px;line-height:1.5;font-weight:600}
.it p{margin:5px 0 0;font-size:13.5px;color:var(--ink2);line-height:1.7;
  display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.it.fresh{background:linear-gradient(90deg,rgba(156,59,46,.045),transparent 60%);
  box-shadow:inset 2px 0 0 var(--live);padding-left:9px;margin-left:-9px}
.it.fresh h4{color:#7d2f24}

.empty{padding:36px 0;text-align:center;color:var(--ink3);font-size:13px}
.note{background:#efece7;border-radius:3px;padding:11px 13px;font-size:12.5px;color:var(--ink2);
  margin:16px 0 0;line-height:1.7}
.totop{opacity:0;pointer-events:none;transition:opacity .25s;position:fixed;right:16px;
  bottom:calc(20px + env(safe-area-inset-bottom,0px));width:38px;height:38px;border-radius:50%;
  background:rgba(26,26,26,.82);color:#fff;display:flex;align-items:center;justify-content:center;
  font-size:14px;box-shadow:0 4px 14px rgba(0,0,0,.18);z-index:30}
.totop.show{opacity:1;pointer-events:auto}
footer{margin-top:30px;padding-top:16px;border-top:1px solid var(--line);
  font-size:11.5px;color:var(--ink3);line-height:1.9;text-align:center}
footer a{text-decoration:underline;text-underline-offset:2px}
.tobrief{display:inline-block;margin-bottom:6px;font-size:12px;color:var(--accent);
  border:1px solid #dcc9c4;border-radius:14px;padding:4px 12px}
@media (max-width:400px){.masthead h1{font-size:25px}.it h4{font-size:15.5px}.bar .upd{display:none}}
"""


def esc(s):
    return html.escape(s or "", quote=False)


def day_label(d, today):
    try:
        dt = datetime.date(*map(int, d.split("-")))
    except Exception:
        return d
    if d == today:
        return "今天 · %d月%d日" % (dt.month, dt.day)
    if (datetime.date(*map(int, today.split("-"))) - dt).days == 1:
        return "昨天 · %d月%d日" % (dt.month, dt.day)
    return "%d月%d日 周%s" % (dt.month, dt.day, WEEK[dt.weekday()])


def load_seen(path, key="urls"):
    if not os.path.exists(path):
        return None
    try:
        raw = json.load(open(path, encoding="utf-8"))
        return set(raw.get(key) or [])
    except Exception:
        return None


def build(data, fresh_urls):
    now = datetime.datetime.now(TZ)
    today = now.strftime("%Y-%m-%d")
    items = data.get("items") or []
    # 页面时间一律用「最新一条新闻的时间」，不用脚本运行时间：
    # 这样没有新增时生成的 HTML 完全一致，git 无 diff，不会产生空提交。
    latest_time = (items[0].get("time") or "")[11:16] if items else "--:--"

    # 只展示今天 + 昨天（昨天最多 40 条，避免页面过长）
    days = OrderedDict()
    for it in items:
        d = (it.get("time") or "")[:10]
        if not d:
            continue
        if d != today and (datetime.date(*map(int, today.split("-"))) -
                           datetime.date(*map(int, d.split("-")))).days > 1:
            continue
        days.setdefault(d, []).append(it)
    trimmed = {}
    for d, lst in days.items():
        trimmed[d] = lst if d == today else lst[:40]

    total_today = sum(len(v) for v in trimmed.values())
    H = []
    A = H.append
    A('<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">')
    A('<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">')
    A('<meta name="theme-color" content="#9c3b2e">')
    A('<meta name="apple-mobile-web-app-capable" content="yes">')
    A('<meta name="mobile-web-app-capable" content="yes">')
    A('<meta name="apple-mobile-web-app-status-bar-style" content="default">')
    A('<meta name="apple-mobile-web-app-title" content="快讯">')
    A('<link rel="manifest" href="manifest.json">')
    A('<link rel="apple-touch-icon" href="icon-180.png">')
    A("<title>快讯 · %d月%d日</title>" % (now.month, now.day))
    A("<style>%s</style></head><body><div class='wrap'>" % CSS)

    A("<header class='masthead'>")
    A("<div class='kicker'><span class='dot'></span>Live Feed</div>")
    A("<h1>快讯</h1>")
    A("<div class='date-line'>%d月%d日 周%s · 每 2 小时更新</div>" % (
        now.month, now.day, WEEK[now.weekday()]))
    A("<div class='stat'><div><b>%d</b>收录</div><div><b>%d</b>本轮新增</div><div><b>%s</b>最新</div></div>" % (
        total_today, len(fresh_urls), latest_time))
    A("</header>")

    A("<div class='bar'>")
    A("<button class='fbtn on' data-k='all'>全部</button>")
    A("<button class='fbtn' data-k='tech'>科技</button>")
    A("<button class='fbtn' data-k='hot'>要闻</button>")
    A("<span class='upd'>最新 %s</span>" % latest_time)
    A("</div>")

    if not trimmed:
        A("<div class='empty'>暂无内容，稍后下拉刷新。</div>")

    for d, lst in trimmed.items():
        A("<section class='day'>")
        A("<div class='day-head'><h2>%s</h2><span>最近 %d 条</span></div>" % (
            day_label(d, today), len(lst)))
        cur_hour, opened = None, False
        for it in lst:
            hh = (it.get("time") or "")[11:13]
            if hh and hh != cur_hour:
                if opened:
                    A("</div>")
                cur_hour = hh
                A("<div class='hour'><h3>%s:00</h3>" % hh)
                opened = True
            fresh = it["url"] in fresh_urls
            cls = "it fresh" if fresh else "it"
            cat = it.get("section") or "资讯"
            ccls = CAT_CLASS.get(cat, "")
            meta = "<span class='cat %s'>%s</span><span class='src'>%s</span>" % (
                ccls, esc(cat), esc(it.get("source") or ""))
            if fresh:
                meta += "<span class='new'>NEW</span>"
            A("<a class='%s' href='%s' target='_blank' rel='noopener' data-k='%s'>" % (
                cls, esc(it["url"]),
                "tech" if (it.get("raw_section") in ("Technology",) or cat == "科技") else
                ("hot" if it.get("hot") else "other")))
            A("<div class='t'>%s</div><div class='c'>" % esc((it.get("time") or "")[11:16]))
            A("<div class='meta'>%s</div>" % meta)
            A("<h4>%s</h4>" % esc(it["title"]))
            if it.get("summary"):
                A("<p>%s</p>" % esc(it["summary"]))
            A("</div></a>")
        if opened:
            A("</div>")
        A("</section>")

    # 昨日截断说明
    if len(days.get(today, [])) == 0:
        A("<div class='note'>今天还没有新条目，源站通常在整点后几分钟更新，稍后再看。</div>")

    A("<footer>")
    A("<a class='tobrief' href='../'>← 返回每日简报</a><br>")
    A("数据来源：AI Agent Space（每 2 小时聚合）<br>数据截至 %s<br>" % (
        (items[0].get("time") or "—").replace("-", "/") if items else "—"))
    A("页面每 2 小时自动重建，新增条目以 NEW 标记；点标题看原文。")
    A("</footer>")
    A("<a class='totop' href='#' aria-label='回到顶部'>↑</a>")
    A("""<script>
var btns=document.querySelectorAll('.fbtn');
btns.forEach(function(b){b.addEventListener('click',function(){
  btns.forEach(function(x){x.classList.remove('on')});b.classList.add('on');
  var k=b.dataset.k;
  document.querySelectorAll('.it').forEach(function(el){
    el.style.display=(k==='all'||el.dataset.k===k)?'':'none';});
  document.querySelectorAll('.hour').forEach(function(g){
    var any=[].some.call(g.querySelectorAll('.it'),function(el){return el.style.display!=='none'});
    g.style.display=any?'':'none';});
})});
window.addEventListener('scroll',function(){
  document.querySelector('.totop').classList.toggle('show',window.scrollY>700)},{passive:true});
</script>""")
    A("</div></body></html>")
    return "\n".join(H)


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "/tmp/live.json"
    data = json.load(open(src, encoding="utf-8"))
    base = os.environ.get("NEWS_OUT_DIR", "public")
    out_dir = os.path.join(base, "live")
    state_dir = os.environ.get("LIVE_STATE_DIR", "data")
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(state_dir, exist_ok=True)

    seen_path = os.path.join(state_dir, "live-seen.json")
    old = load_seen(seen_path)
    first_run = old is None
    old = old or set()

    items = data.get("items") or []
    urls = [it["url"] for it in items]
    fresh = [u for u in urls if u not in old]

    # 首次运行没有基线：页面全部算"新增"没有意义，改为不标记、不推送
    fresh_urls = set() if first_run else set(fresh[:60])

    doc = build(data, fresh_urls)
    open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8").write(doc)

    # 状态：保留最近 900 条，避免文件无限增长
    merged = list(OrderedDict.fromkeys(urls + sorted(old)))
    json.dump({"updated": (items[0].get("time") if items else ""), "urls": merged[:900]},
              open(seen_path, "w", encoding="utf-8"), ensure_ascii=False, indent=0)

    # 供推送使用：本轮新增的完整条目（只取最近 3 小时，防止补跑时推旧闻）
    now = datetime.datetime.now(TZ)
    fresh_items = []
    for it in items:
        if it["url"] not in fresh_urls:
            continue
        try:
            t = datetime.datetime.strptime(it["time"], "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
            if (now - t).total_seconds() > 3 * 3600:
                continue
        except Exception:
            pass
        fresh_items.append(it)
    new_path = os.environ.get("LIVE_NEW_PATH", "/tmp/live_new.json")
    json.dump({"fetched_at": data.get("fetched_at"), "first_run": first_run,
               "items": fresh_items[:12]},
              open(new_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    stats = {"html_bytes": len(doc.encode("utf-8")), "items": len(items),
             "today": len([x for x in items if (x.get("time") or "").startswith(
                 now.strftime("%Y-%m-%d"))]),
             "fresh": len(fresh_items), "first_run": first_run,
             "latest": items[0].get("time") if items else ""}
    json.dump(stats, open("/tmp/live_stats.json", "w", encoding="utf-8"), ensure_ascii=False)
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()
