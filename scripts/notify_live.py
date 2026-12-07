#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把快讯新增条目推到企业微信群机器人。无新增则静默退出。"""
import json, os, re, sys, datetime, urllib.request

TZ = datetime.timezone(datetime.timedelta(hours=8))
MAX_BYTES = 3800  # 企业微信 markdown 上限 4096，留余量


def post(webhook, payload):
    req = urllib.request.Request(
        webhook,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", "ignore")


def clean(s):
    s = re.sub(r"<[^>]+>", "", s or "")
    s = re.sub(r"[ \t\r\n　]+", " ", s).strip()
    return s


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "/tmp/live_new.json"
    page = sys.argv[2] if len(sys.argv) > 2 else "https://liilip.github.io/daily-news/live/"
    hook = os.environ.get("WEWORK_WEBHOOK", "").strip()
    if not hook:
        print("未配置 WEWORK_WEBHOOK，跳过推送")
        return

    data = json.load(open(src, encoding="utf-8"))
    items = data.get("items") or []
    if data.get("first_run"):
        print("首次运行，只建页面不推送")
        return
    if not items:
        print("本轮无新增，不推送")
        return

    now = datetime.datetime.now(TZ)
    head = "**AI 快讯 · %s 更新**\n> 本轮新增 <font color=\"warning\">%d</font> 条\n%s\n" % (
        now.strftime("%H:%M"), len(items), page)

    body = []
    for it in items:
        t = (it.get("time") or "")[11:16]
        cat = it.get("section") or "资讯"
        title = clean(it.get("title"))
        line = "**%s** `%s` [%s](%s)" % (t, cat, title[:60], it["url"])
        body.append(line)

    tail = "\n**🔗 快讯页**\n%s" % page
    out, size = head, len(head.encode("utf-8"))
    for line in body:
        b = len(("\n" + line).encode("utf-8"))
        if size + b + len(tail.encode("utf-8")) > MAX_BYTES:
            break
        out += "\n" + line
        size += b
    out += tail

    try:
        res = post(hook, {"msgtype": "markdown", "markdown": {"content": out}})
        print("推送结果:", res)
    except Exception as e:
        print("推送失败:", e, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
