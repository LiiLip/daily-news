#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""每日新闻抓取：Spyglass(国际，按地区覆盖) + AI观潮(早报 + 热门事件)。"""
import json, re, sys, datetime, urllib.request, html as _html
from opencc import OpenCC

CC = OpenCC("t2s")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
TZ = datetime.timezone(datetime.timedelta(hours=8))

# 台湾译名/用语 -> 大陆常用说法（在 t2s 之后执行）
TERMS = [
    ("五角大厦", "五角大楼"), ("科隆尼哈尔", "科隆尼尔"),
    ("升腾", "昇腾"),
    ("华伦巴菲特", "沃伦·巴菲特"), ("波克夏海瑟威", "伯克希尔·哈撒韦"), ("波克夏", "伯克希尔"),
    ("泽伦斯基", "泽连斯基"), ("辉达", "英伟达"), ("川普", "特朗普"), ("蒲亭", "普京"),
    ("雷朋", "勒庞"), ("北韩", "朝鲜"), ("南韩", "韩国"), ("叶门", "也门"),
    ("茅利塔尼亚", "毛里塔尼亚"), ("奈及利亚", "尼日利亚"), ("沙乌地阿拉伯", "沙特阿拉伯"),
    ("沙乌地", "沙特"), ("阿联", "阿联酋"), ("青年运动", "胡塞武装"), ("圣婴", "厄尔尼诺"),
    ("加萨", "加沙"), ("屯垦", "定居"), ("艾普斯坦", "爱泼斯坦"), ("参院", "参议院"),
    ("众院", "众议院"), ("华府", "华盛顿"), ("飞弹", "导弹"), ("巡弋", "巡航"),
    ("匿踪", "隐身"), ("资料中心", "数据中心"), ("通膨", "通胀"), ("课征", "征收"),
    ("报导", "报道"), ("矢言", "誓言"), ("次卿", "副国务卿"), ("国是访问", "国事访问"),
    ("晶片", "芯片"), ("参众两院", "两院"), ("马克宏", "马克龙"),
]


def zh(s):
    s = CC.convert(s or "")
    for a, b in TERMS:
        s = s.replace(a, b)
    return s


def get(url, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")


def strip_tags(s):
    s = re.sub(r"<script.*?</script>", "", s, flags=re.S)
    s = re.sub(r"<[^>]+>", "", s)
    # 源站存在双重转义（如 &amp;#8217;），解两遍才能还原成 ’
    s = _html.unescape(_html.unescape(s.replace("&nbsp;", " ")))
    return re.sub(r"[ \t]+", " ", s.replace("\xa0", " ")).strip()


def is_en(s):
    """判断是否英文为主（用于后续翻译标记）"""
    if not s:
        return False
    letters = len(re.findall(r"[A-Za-z]", s))
    han = len(re.findall(r"[\u4e00-\u9fa5]", s))
    return letters > 20 and han < letters * 0.15


# ---------------- Spyglass ----------------
# 长的、更具体的写在前面
COUNTRIES = [
    ("台湾", "亚洲", ["台湾", "台北", "赖清德"]),
    ("朝鲜", "亚洲", ["朝鲜", "北韩", "金正恩", "平壤"]),
    ("日本", "亚洲", ["日本", "东京", "日银", "日元", "高市"]),
    ("韩国", "亚洲", ["韩国", "南韩", "首尔", "韩联社"]),
    ("中国", "亚洲", ["中国", "北京", "习近平", "中共", "上海", "香港", "国务院台办"]),
    ("印度", "亚洲", ["印度", "莫迪", "新德里"]),
    ("东南亚", "亚洲", ["新加坡", "马来西亚", "越南", "泰国", "印尼", "菲律宾", "缅甸", "柬埔寨", "安华"]),
    ("巴基斯坦", "亚洲", ["巴基斯坦", "阿富汗", "孟加拉", "斯里兰卡", "尼泊尔"]),
    ("中亚", "亚洲", ["哈萨克", "乌兹别克", "吉尔吉斯", "塔吉克", "土库曼"]),
    ("中东", "亚洲", ["以色列", "伊朗", "黎巴嫩", "叙利亚", "沙特", "也门", "伊拉克", "阿联酋", "加沙", "真主党", "胡塞", "巴勒斯坦", "土耳其", "卡塔尔", "约旦"]),
    ("俄罗斯", "欧洲", ["俄罗斯", "莫斯科", "普京", "克里姆林宫"]),
    ("乌克兰", "欧洲", ["乌克兰", "基辅", "泽连斯基"]),
    ("英国", "欧洲", ["英国", "伦敦", "唐宁街", "泰晤士"]),
    ("德国", "欧洲", ["德国", "柏林", "科隆"]),
    ("法国", "欧洲", ["法国", "巴黎", "马克龙", "马克宏", "勒庞"]),
    ("意大利", "欧洲", ["意大利", "罗马", "梅洛尼"]),
    ("西班牙", "欧洲", ["西班牙", "马德里"]),
    ("北欧", "欧洲", ["瑞典", "挪威", "丹麦", "芬兰", "冰岛"]),
    ("波罗的海", "欧洲", ["爱沙尼亚", "拉脱维亚", "立陶宛"]),
    ("中东欧", "欧洲", ["波兰", "捷克", "匈牙利", "罗马尼亚", "塞尔维亚", "奥地利", "瑞士", "荷兰", "比利时", "希腊", "葡萄牙", "爱尔兰"]),
    ("欧盟机构", "欧洲", ["欧盟", "北约", "欧洲议会", "布鲁塞尔"]),
    ("美国", "北美", ["美国", "华盛顿", "白宫", "特朗普", "参议院", "众议院", "美联储", "加州", "纽约", "硅谷", "巴菲特", "伯克希尔", "黄仁勋", "英伟达", "微软", "亚马逊", "苹果", "谷歌", "福特", "通用汽车"]),
    ("加拿大", "北美", ["加拿大", "渥太华", "多伦多"]),
    ("墨西哥", "北美", ["墨西哥"]),
    ("非洲", "其他", ["毛里塔尼亚", "尼日利亚", "埃及", "南非", "肯尼亚", "埃塞俄比亚", "苏丹", "利比亚", "塞内加尔", "毛里塔尼亚", "索马里", "刚果", "加纳", "摩洛哥", "阿尔及利亚", "突尼斯", "津巴布韦"]),
    ("拉美", "其他", ["巴西", "阿根廷", "智利", "委内瑞拉", "哥伦比亚", "秘鲁", "古巴", "萨尔瓦多", "厄瓜多尔", "玻利维亚", "海地"]),
    ("大洋洲", "其他", ["澳大利亚", "新西兰", "澳洲"]),
]


def classify(title, body):
    """取标题中最早出现的国家（新闻主体通常在前）；标题无国家时看正文。"""
    if "台湾" in title:
        return "亚洲", "台湾"
    for text in (title, body or ""):
        best, pos = None, 10 ** 9
        for name, region, kws in COUNTRIES:
            for k in kws:
                p = text.find(k)
                if 0 <= p < pos:
                    pos, best = p, (region, name)
        if best:
            return best
    return "其他", "国际"


def fetch_spyglass(limit=60):
    html = get("https://spyglassnews.com/zh")
    arts = re.findall(r'<article class="seo-story">(.*?)</article>', html, re.S)
    out = []
    for a in arts[:limit]:
        m = re.search(r'<h2><a href="([^"]+)">(.*?)</a></h2>', a, re.S)
        if not m:
            continue
        href, title = m.group(1), zh(strip_tags(m.group(2)))
        tm = re.search(r'<time datetime="([^"]+)"', a)
        ps = [zh(strip_tags(p)) for p in re.findall(r"<p>(.*?)</p>", a, re.S)]
        ps = [p for p in ps if p]
        sources = re.findall(r'<li><a href="([^"]+)"[^>]*>(.*?)</a></li>', a, re.S)
        region, country = classify(title, ps[0] if ps else "")
        out.append({
            "title": title,
            "date": tm.group(1) if tm else "",
            "body": ps[0] if ps else "",
            "why": ps[1] if len(ps) > 1 else "",
            "region": region,
            "country": country,
            "link": "https://spyglassnews.com" + href if href.startswith("/") else href,
            "sources": [strip_tags(s[1]) for s in sources][:3],
        })
    return out


def pick_by_region(items, quotas=(("亚洲", 8), ("欧洲", 6), ("北美", 5), ("其他", 1))):
    """按地区配额 + 国家轮转挑选，保证覆盖到多个国家。"""
    pools = {}
    for it in items:
        pools.setdefault(it["region"], []).append(it)
    picked, used = [], set()

    def take(pool, n, per_country=1, prefer=None):
        got = []
        if prefer:
            for c in prefer:
                for it in pool:
                    if it["country"] == c and it not in got:
                        got.append(it)
                        break
        groups = {}
        for it in pool:
            if it in got:
                continue
            groups.setdefault(it["country"], []).append(it)
        counts = {}
        progress = True
        while progress and len(got) < n:
            progress = False
            for c, lst in groups.items():
                if len(got) >= n:
                    break
                idx = counts.get(c, 0)
                if idx < len(lst) and idx < per_country:
                    got.append(lst[idx])
                    counts[c] = idx + 1
                    progress = True
        return got

    for region, q in quotas:
        pool = [x for x in pools.get(region, []) if id(x) not in used]
        prefer = ["俄罗斯", "乌克兰"] if region == "欧洲" else None
        got = take(pool, q, per_country=2 if region == "亚洲" else 1, prefer=prefer)
        for it in got:
            used.add(id(it))
        picked += got

    if len(picked) < 20:
        for it in items:
            if len(picked) >= 20:
                break
            if id(it) not in used:
                picked.append(it)
                used.add(id(it))

    order = {"亚洲": 0, "欧洲": 1, "北美": 2, "其他": 3}
    picked.sort(key=lambda x: order.get(x["region"], 9))
    return picked[:20]


# ---------------- AI观潮 ----------------
def flight_text(html):
    chunks = re.findall(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)', html)
    buf = []
    for c in chunks:
        try:
            buf.append(json.loads(c))
        except Exception:
            pass
    return "".join(buf)


def _balance(text, open_ch, close_ch, start):
    depth, in_str, esc = 0, False, False
    for k in range(start, len(text)):
        ch = text[k]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == open_ch:
                depth += 1
            elif ch == close_ch:
                depth -= 1
                if depth == 0:
                    return k
    return -1


def extract_json(text, key, container="["):
    i = text.find('"%s":%s' % (key, container))
    if i < 0:
        return None
    j = text.index(container, i)
    k = _balance(text, container, "]" if container == "[" else "}", j)
    if k < 0:
        return None
    try:
        return json.loads(text[j:k + 1])
    except Exception:
        return None


def parse_daily(url):
    t = flight_text(get(url))
    if not t:
        return None
    sections = extract_json(t, "sections") or []
    headlines = extract_json(t, "headlines") or []
    meta = {}
    m = re.search(r'"date":"(\d{4}-\d{2}-\d{2})","edition":"(\w+)"', t)
    if m:
        meta["date"], meta["edition"] = m.group(1), m.group(2)
    items, seen = [], set()
    for it in headlines + [x for s in sections for x in (s.get("items") or [])]:
        cid = it.get("content_id") or it.get("id")
        if not cid or cid in seen:
            continue
        seen.add(cid)
        items.append({
            "title": it.get("title", ""),
            "summary": it.get("summary", ""),
            "section": it.get("section_name", ""),
            "source": it.get("source_name", ""),
            "url": it.get("url", ""),
            "page": "https://aiguanchao.com/items/%s" % cid,
            "rank": it.get("rank", 999),
        })
    return {"meta": meta, "items": items}


def fetch_aiguanchao():
    now = datetime.datetime.now(TZ)
    cands = []
    for d in range(0, 3):
        day = now - datetime.timedelta(days=d)
        for slot, hour in (("morning", 8), ("evening", 20)):
            t = day.replace(hour=hour, minute=20, second=0, microsecond=0)
            if t <= now:
                cands.append((t, day.strftime("%Y-%m-%d"), slot))
    cands.sort(key=lambda x: x[0], reverse=True)
    tried = []
    for _t, day, slot in cands:
        url = "https://aiguanchao.com/daily/%s/%s" % (day, slot)
        try:
            res = parse_daily(url)
        except Exception as e:
            tried.append((url, str(e)))
            continue
        meta = (res or {}).get("meta") or {}
        # 关键校验：期次日期必须与请求日期一致，且条目足够。
        # AI观潮对"尚未生成"的期次会返回一个 published 但 total_items=0 的空壳，
        # 若只看条数就会误抓；若只看 200 就会把空壳当成功。
        if not res or meta.get("date") != day or len(res["items"]) < 15:
            tried.append((url, "empty:%s/%s" % (meta.get("date"), len(res["items"]) if res else 0)))
            continue
        res["url"] = url
        res["tried"] = tried
        res["is_today"] = (day == now.strftime("%Y-%m-%d"))
        res["stale_days"] = (now.date() - datetime.date(*map(int, day.split("-")))).days
        return res
    return {"url": None, "items": [], "meta": {}, "tried": tried}


def fetch_aiagentspace(limit=20):
    """备用源：AI Agent Space News（https://aiagentspace.cc/news/）。
    每 2 小时聚合一次国际媒体，自带中文标题与中文摘要；优先取 Technology 分类，
    不足时用严格 AI 关键词补齐。"""
    page = get("https://aiagentspace.cc/news/")
    arts = re.findall(r'<article class="news-card".*?</article>', page, re.S)
    rows, seen = [], set()
    for a in arts:
        m = re.search(r'<h3><a[^>]+href="([^"]+)"[^>]*>(.*?)</a></h3>', a, re.S)
        pm = re.search(r'<p>(.*?)</p>', a, re.S)
        if not m:
            continue
        title = strip_tags(m.group(2))
        # 聚合源常在标题末尾带「 - 路透中文网」这类后缀，去掉以免重复显示来源
        title = re.sub(r"\s+-\s+[^-—]{2,12}$", "", title).strip()
        summary = strip_tags(pm.group(1)) if pm else ""
        # 源站摘要常以「...」「……」收尾，去掉以免和页面排版叠加
        summary = re.sub(r"(?:[.．]{2,}|…+)\s*$", "", summary).strip()
        if not title or title in seen:
            continue
        # 站内部分条目只有「打开原文查看详情。」，没有信息量
        if len(summary) < 25:
            continue
        seen.add(title)
        cat = re.search(r'data-category="([^"]*)"', a)
        src = re.search(r'data-source="([^"]*)"', a)
        tm = re.search(r'(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}) UTC', a)
        local = ""
        if tm:
            try:
                u = datetime.datetime.strptime("%s %s" % (tm.group(1), tm.group(2)), "%Y-%m-%d %H:%M")
                local = (u + datetime.timedelta(hours=8)).strftime("%m-%d %H:%M")
            except Exception:
                local = ""
        rows.append({
            "title": title,
            "summary": summary,
            "section": cat.group(1) if cat else "News",
            "source": src.group(1) if src else "AI Agent Space",
            "time": local,
            "url": m.group(1),
            "page": m.group(1),
            "rank": len(rows) + 1,
            "_tech": (cat.group(1).lower() == "technology") if cat else False,
        })

    AI_KW = re.compile(r"\bAI\b|人工智能|大模型|智能体|算力|芯片|半导体|英伟达|OpenAI|Anthropic|"
                       r"ChatGPT|Claude|Gemini|数据中心|机器学习|算法", re.I)
    # 同一事件（如英伟达听证）在榜上可能占七八条，限制每个主题的条数，保证可读性
    def theme(x):
        t = x["title"]
        if re.search(r"英伟达|Nvidia|黄仁勋|Megaspeed|泰特|Teter", t, re.I):
            return "nvidia"
        if re.search(r"巴菲特|伯克希尔", t):
            return "buffett"
        return ""

    pool = [x for x in rows if x["_tech"]]
    pool += [x for x in rows if not x["_tech"] and AI_KW.search(x["title"])]
    pool += [x for x in rows if not x["_tech"] and not AI_KW.search(x["title"])
             and AI_KW.search(x["summary"][:60])]

    picked, count = [], {}
    for cap in (3, 5, 99):  # 先严后松，确保凑够 20 条
        for x in pool:
            if len(picked) >= limit:
                break
            if x in picked:
                continue
            k = theme(x)
            if k and count.get(k, 0) >= cap:
                continue
            picked.append(x)
            if k:
                count[k] = count.get(k, 0) + 1
        if len(picked) >= limit:
            break
    for x in picked:
        x.pop("_tech", None)
    return picked[:limit]


def fetch_hot(limit=12):
    """AI观潮热门事件（48 小时内多家媒体报道，按热度排序）"""
    html = get("https://aiguanchao.com/hot")
    out, seen = [], set()
    pat = re.compile(
        r'<a[^>]+href="/items/([0-9a-f]{20,})"[^>]*>(.*?)</a>\s*<p[^>]*>(.*?)</p>(.*?)(?=<li|</ul|</div><script|$)',
        re.S)
    for m in pat.finditer(html):
        cid, title, summary, rest = m.group(1), strip_tags(m.group(2)), strip_tags(m.group(3)), m.group(4)
        if cid in seen or not title:
            continue
        seen.add(cid)
        rep = re.search(r">(\d+)\s*家报道<", rest)
        spans = re.findall(r'<span[^>]*>([^<]+)</span>', rest)
        times = [s.strip() for s in spans if re.match(r"^\d{1,2}/\d{1,2}\s+\d{1,2}:\d{2}$", s.strip())]
        names = [s.strip() for s in spans if s.strip() and s.strip() not in times and "家报道" not in s.strip()]
        out.append({
            "title": title,
            "summary": summary,
            "reports": int(rep.group(1)) if rep else 0,
            "source": names[-1] if names else "",
            "time": times[0] if times else "",
            "page": "https://aiguanchao.com/items/%s" % cid,
        })
        if len(out) >= limit:
            break
    return out


def fetch_hot_fallback(limit=10):
    """热门事件兜底：AI观潮榜单停更时，取 AI Agent Space 的 Top 分类要闻。

    Top 里混着纽约时报的专栏（「法庭拥挤是一个糟糕的主意」这类），
    优先取路透社的硬新闻，不够再用其他来源补齐。
    """
    html = get("https://aiagentspace.cc/news/")
    arts = re.findall(r'<article class="news-card".*?</article>', html, re.S)
    now = datetime.datetime.now(datetime.timezone.utc)
    reuters, others, seen = [], [], set()

    for a in arts:
        c = re.search(r'data-category="([^"]*)"', a)
        if not c or c.group(1) != "Top":
            continue
        tm = re.search(r'(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}) UTC', a)
        if not tm:
            continue
        try:
            dt = datetime.datetime.strptime(
                tm.group(1) + " " + tm.group(2), "%Y-%m-%d %H:%M"
            ).replace(tzinfo=datetime.timezone.utc)
        except ValueError:
            continue
        if (now - dt).total_seconds() > 48 * 3600:
            continue
        t = re.search(r'<h2[^>]*>(.*?)</h2>', a, re.S) or re.search(r'<h3[^>]*>(.*?)</h3>', a, re.S)
        if not t:
            continue
        title = zh(strip_tags(t.group(1)))
        # 去掉标题尾部的「 - 来源」
        title = re.sub(r"\s*[-–]\s*[^-–]{2,14}$", "", title).strip()
        # 书评、影评不是事件
        if not title or title in seen or "《" in title or "》" in title:
            continue
        seen.add(title)

        p = re.search(r'<p[^>]*>(.*?)</p>', a, re.S)
        sm = zh(strip_tags(p.group(1)))[:120] if p else ""
        # 摘要常以标题开头重复一遍，去掉；去掉后只剩来源名就不要了
        if sm.startswith(title):
            sm = sm[len(title):].lstrip(" -–—·，,。")
        if len(sm) < 8:
            sm = ""

        src = re.search(r'data-source="([^"]*)"', a)
        src = src.group(1) if src else ""
        link = re.search(r'href="([^"]+)"', a)
        href = link.group(1) if link else ""
        if href.startswith("/"):
            href = "https://aiagentspace.cc" + href

        row = {
            "title": title,
            "summary": sm,
            "reports": 0,
            "source": "AI Agent Space",
            "time": (dt + datetime.timedelta(hours=8)).strftime("%m/%d %H:%M"),
            "page": href or "https://aiagentspace.cc/news/",
        }
        (reuters if "Reuters" in src else others).append(row)

    return (reuters[:limit] + others[:limit])[:limit]


if __name__ == "__main__":
    result = {"fetched_at": datetime.datetime.now(TZ).strftime("%Y-%m-%d %H:%M")}
    try:
        all_intl = fetch_spyglass()
        result["intl_all"] = len(all_intl)
        result["intl"] = pick_by_region(all_intl)
    except Exception as e:
        result["intl"] = []
        result["intl_error"] = str(e)
    try:
        daily = fetch_aiguanchao()
    except Exception as e:
        daily = {"items": []}
        result["hot_daily_error"] = str(e)
    # 源站当日为空（或只能拿到旧期次）时，切到备用源，避免"今天和昨天一样"
    if not daily.get("is_today"):
        try:
            alt = fetch_aiagentspace()
        except Exception as e:
            alt = []
            result["fallback_error"] = str(e)
        if len(alt) >= 10:
            daily = {
                "items": alt,
                "meta": {"date": datetime.datetime.now(TZ).strftime("%Y-%m-%d"),
                         "edition": "morning"},
                "is_today": True,
                "stale_days": 0,
                "fallback": True,
                "fallback_source": "AI Agent Space",
                "origin": {"meta": daily.get("meta"), "tried": daily.get("tried")},
            }
            result["fallback_used"] = True
    result["hot_daily"] = daily
    try:
        result["events"] = fetch_hot()
        # 记录榜单里最新一条的时间，用于判断源站是否还在更新
        ts = [x.get("time") for x in result["events"] if x.get("time")]
        result["events_latest"] = ts[0] if ts else ""
    except Exception as e:
        result["events"] = []
        result["events_error"] = str(e)

    # AI观潮停更时榜单会一直是空的，改用备用源的要闻补上，避免页面开天窗
    if not result["events"]:
        try:
            alt_hot = fetch_hot_fallback()
            if alt_hot:
                result["events"] = alt_hot
                result["events_fallback"] = True
                result["events_latest"] = alt_hot[0].get("time") or ""
        except Exception as e:
            result["events_fallback_error"] = str(e)

    need = []
    for x in result.get("intl") or []:
        if is_en(x["title"]) or is_en(x["body"]):
            need.append({"kind": "intl", "title": x["title"]})
    for x in (result.get("hot_daily") or {}).get("items", []):
        if is_en(x["title"]):
            need.append({"kind": "daily", "title": x["title"]})
    for x in result.get("events") or []:
        if is_en(x["title"]):
            need.append({"kind": "event", "title": x["title"]})
    result["needs_translation"] = need

    out = sys.argv[1] if len(sys.argv) > 1 else None
    data = json.dumps(result, ensure_ascii=False, indent=1)
    if out:
        open(out, "w", encoding="utf-8").write(data)
        print("saved %s | intl=%d hot=%d events=%d need_translate=%d" % (
            out, len(result.get("intl") or []),
            len((result.get("hot_daily") or {}).get("items") or []),
            len(result.get("events") or []), len(need)))
    else:
        print(data)
