#!/usr/bin/env python3
"""把简报要闻推送到企业微信群机器人。

环境变量：WEWORK_WEBHOOK（群机器人完整地址）
用法：python scripts/notify_wechat.py [public/index.html]
"""
import html
import json
import os
import re
import sys
import time
import urllib.request

PAGE = sys.argv[1] if len(sys.argv) > 1 else "public/index.html"
SITE = "https://liilip.github.io/daily-news/"
LIMIT = 4000  # 企业微信 markdown 上限 4096 字节，留余量


def section(doc, name):
    i = doc.find("<section class='sec' id='%s'>" % name)
    if i < 0:
        return ""
    j = doc.find("<section class='sec' id=", i + 10)
    return doc[i:j if j > 0 else len(doc)]


def clean(s):
    s = re.sub(r"<[^>]+>", "", s)
    return html.unescape(s).strip()


def first_sentence(text, limit=34):
    text = re.sub(r"\s+", "", text)
    m = re.match(r"[^。！？]{8,}?[。！？]", text)
    out = m.group(0) if m else text[:limit]
    if len(out) > limit:
        out = out[:limit].rstrip("，、；") + "…"
    return out


def cards(seg, marker):
    """按起始标记切块，避免非贪婪正则在嵌套 div 上过早结束。"""
    idx = [m.start() for m in re.finditer(marker, seg)]
    out = []
    for k, i in enumerate(idx):
        j = idx[k + 1] if k + 1 < len(idx) else len(seg)
        block = seg[i:j]
        t = re.search(r"<h4>(.*?)</h4>", block, re.S)
        p = re.search(r"<p>(.*?)</p>", block, re.S)
        if t:
            out.append((clean(t.group(1)), clean(p.group(1)) if p else ""))
    return out


def build():
    doc = open(PAGE, encoding="utf-8").read()
    m = re.search(r"<title>每日新闻 · (.*?)</title>", doc)
    day = m.group(1) if m else "今日"
    intl = cards(section(doc, "intl"), r"<article class='news'>")
    ai = cards(section(doc, "ai"), r"<div class='ai-item'>")
    ev = cards(section(doc, "events"), r"<div class='ev'>")

    def block(title, items, n):
        lines = ["**%s**" % title]
        for i, (t, b) in enumerate(items[:n], 1):
            lines.append("%d. %s" % (i, t))
            if b:
                lines.append("　　" + first_sentence(b))
        lines.append("")
        return lines

    out = ["## %s简报" % day, ""]
    out += block("国际要闻", intl, 5)
    out += block("AI 日报", ai, 5)
    out += block("热门事件", ev, 3)
    out += ["[📖 完整简报：%d + %d + %d 条，含正文与来源](%s)"
            % (len(intl), len(ai), len(ev), SITE)]
    text = "\n".join(out)

    # 按字节兜底截断，保证不超限
    while len(text.encode("utf-8")) > LIMIT:
        text = text[: int(len(text) * 0.95)]
    return day, text


def send(hook, title, content):
    body = json.dumps({"msgtype": "markdown",
                       "markdown": {"content": content}}, ensure_ascii=False).encode()
    req = urllib.request.Request(hook, data=body,
                                 headers={"Content-Type": "application/json"})
    err = ""
    for _ in range(3):
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                res = json.loads(r.read().decode())
            if res.get("errcode") == 0:
                return True, "ok"
            return False, str(res)[:200]
        except Exception as e:
            err = str(e)[:150]
            time.sleep(3)
    return False, err


if __name__ == "__main__":
    hook = os.environ.get("WEWORK_WEBHOOK", "").strip()
    if not hook:
        print("未配置 WEWORK_WEBHOOK，跳过推送")
        sys.exit(0)
    day, content = build()
    print("字节数：", len(content.encode("utf-8")))
    ok, msg = send(hook, day, content)
    print(("推送成功：" if ok else "推送失败：") + msg)
    print("---- 预览 ----")
    print(content)
    sys.exit(0)
