#!/usr/bin/env python3
"""心跳调度器

GitHub 对免费仓库的 schedule 有严格限流（实测本仓库约 8 小时才投递一次，
08:20 的简报会被拖到 16:03 甚至 21:42）。只改 cron 表达式解决不了。

这里换一条路：不再指望 GitHub 在 8 点叫醒我们，而是让一个长任务自己
维持连续运行——跑 5.5 小时，结束前用 workflow_dispatch 触发下一棒，
形成 24 小时不断的调度链。到点后由它去触发原来的 daily.yml / live.yml，
抓取、排版、推送逻辑完全不变。

任何一棒断掉（dispatch 失败、runner 被回收），最多等到下一次 schedule
唤醒即可重新接上，不会影响已发布页面。
"""

import datetime
import os
import sys
import time

import requests

TZ = datetime.timezone(datetime.timedelta(hours=8))
REPO = os.environ.get("GITHUB_REPOSITORY", "LiiLip/daily-news")
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN", "")
API = "https://api.github.com/repos/%s/actions/workflows/" % REPO
HEAD = {
    "Authorization": "Bearer " + TOKEN,
    "Accept": "application/vnd.github+json",
}

SHIFT = 5 * 3600 + 25 * 60   # 运行到 5 小时 25 分开始交接
LIMIT = 5 * 3600 + 45 * 60   # 交接一直失败时的兜底退出点


def bj():
    return datetime.datetime.now(TZ)


def log(msg):
    print("%s  %s" % (bj().strftime("%m-%d %H:%M:%S"), msg), flush=True)


def dispatch(workflow):
    """触发指定工作流，返回是否成功。"""
    for _ in range(4):
        try:
            r = requests.post(
                API + workflow + "/dispatches",
                headers=HEAD,
                json={"ref": "main"},
                timeout=20,
            )
            if r.status_code in (201, 204):
                log("触发 %-9s 成功" % workflow)
                return True
            log("触发 %-9s 失败 %d %s" % (workflow, r.status_code, r.text[:120]))
            if r.status_code in (401, 403, 404):
                return False
        except Exception as e:
            log("触发 %-9s 异常 %s" % (workflow, type(e).__name__))
        time.sleep(6)
    return False


def main():
    if not TOKEN:
        log("缺少令牌，无法调度")
        sys.exit(1)

    start = time.time()
    daily_done = None          # 已触发简报的日期
    live_done = None           # 已触发快讯的 "日期-小时"
    last_beat = 0.0
    log("心跳启动，本次计划运行 5.5 小时")

    while True:
        elapsed = time.time() - start
        now = bj()
        hhmm = now.strftime("%H:%M")
        day = now.strftime("%F")

        # ---- 到点任务：先处理，避免卡在交接窗口里漏掉 ----

        # 每日简报：08:20 之后、09:10 之前触发一次（给交接留出余量）
        if "08:20" <= hhmm <= "09:10" and daily_done != day:
            if dispatch("daily.yml"):
                daily_done = day

        # 快讯：偶数小时的 10-28 分触发一次
        if now.hour % 2 == 0 and 10 <= now.minute <= 28:
            key = "%s-%02d" % (day, now.hour)
            if live_done != key:
                if dispatch("live.yml"):
                    live_done = key

        # ---- 交接 ----
        if elapsed >= SHIFT:
            log("已运行 %.1f 小时，开始交接" % (elapsed / 3600))
            if dispatch("pulse.yml"):
                log("交接完成，本棒退出")
                return
            if elapsed >= LIMIT:
                log("交接失败且到达上限，退出，等待下一次定时唤醒")
                return
            time.sleep(60)
            continue

        # ---- 每 10 分钟打一次心跳，便于在 Actions 日志里确认存活 ----
        if time.time() - last_beat > 600:
            last_beat = time.time()
            log("心跳正常，已运行 %.1f 小时" % (elapsed / 3600))

        time.sleep(30)


if __name__ == "__main__":
    main()
