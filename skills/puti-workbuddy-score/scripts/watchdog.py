#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WorkBuddy 积分事件触发器（watchdog）

检测两类事件并自动领取积分：
  1. 启动事件：WorkBuddy 桌面端进程从「无」变为「有」
  2. 切号事件：登录态文件里的 account.uid 发生变化（含国内版 / AI 版两个文件）

设计要点：
  - 纯 Python 标准库，无第三方依赖。
  - 每 POLL_INTERVAL 秒轮询一次，CPU 占用可忽略。
  - 冷却去重：同一 uid 在 COOLDOWN_SECONDS 内只触发一次，避免 token 刷新、
    进程抖动导致重复领取。签到本身幂等，冷却只是额外保护。
  - 状态写入 state.json；日志写入 watchdog.log（均在脚本同目录）。
  - 触发动作：调用 auto_daily.py --mode daily（签到 + 连登兑换 + 派猫猫）。
    首次启动时若 WorkBuddy 已在运行，会立即触发一次「启动补领」。

用法：
  python3 watchdog.py            # 前台常驻运行（由 launchd 拉起）
  python3 watchdog.py --once     # 只检测一次并按需触发（用于手动验证）
"""

import os
import sys
import json
import time
import hashlib
import subprocess
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STATE_FILE = os.path.join(HERE, "watchdog_state.json")
LOG_FILE = os.path.join(HERE, "watchdog.log")
DAILY_SCRIPT = os.path.join(HERE, "auto_daily.py")

POLL_INTERVAL = 15          # 轮询间隔（秒）
COOLDOWN_SECONDS = 1800     # 同一 uid 触发冷却（秒），30 分钟
PROCESS_PATTERN = "/Applications/WorkBuddy.app"  # pgrep -f 匹配串

# 登录态文件候选（国内版 + AI 版），切号时会重写
AUTH_FILES = [
    os.path.expanduser("~/.workbuddy/auth/workbuddy-desktop.info"),
    os.path.expanduser("~/Library/Application Support/CodeBuddyExtension/Data/Public/auth/workbuddy-desktop.info"),
    os.path.expanduser("~/Library/Application Support/CodeBuddyExtension/Data/Public/auth/workbuddy-desktop-ai.info"),
]


def log(msg):
    line = "[%s] %s" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), msg)
    print(line, flush=True)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def load_state():
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_state(state):
    try:
        tmp = STATE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
        os.replace(tmp, STATE_FILE)
    except Exception as e:
        log("保存状态失败: %s" % e)


def current_uid():
    """返回当前有效登录态的 uid；读取失败返回 None。"""
    candidates = []
    for path in AUTH_FILES:
        if not os.path.isfile(path):
            continue
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            uid = (data.get("account") or {}).get("uid")
            domain = (data.get("auth") or {}).get("domain") or ""
            if uid:
                candidates.append((os.path.getmtime(path), uid, domain))
        except Exception:
            continue
    if not candidates:
        return None
    # 取最近更新的那份登录态
    candidates.sort(key=lambda x: x[0], reverse=True)
    _, uid, domain = candidates[0]
    return "%s|%s" % (uid, domain)


def process_running():
    """检测 WorkBuddy 进程是否存在。"""
    try:
        r = subprocess.run(
            ["pgrep", "-f", PROCESS_PATTERN],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=5,
        )
        return r.returncode == 0 and bool(r.stdout.strip())
    except Exception:
        return False


def run_daily(reason):
    """触发积分领取脚本。"""
    log("触发积分领取（原因: %s）" % reason)
    try:
        r = subprocess.run(
            [sys.executable, DAILY_SCRIPT, "--mode", "daily"],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            timeout=120, cwd=ROOT,
        )
        out = r.stdout.decode("utf-8", "replace").strip()
        log("领取结果 (exit=%s): %s" % (r.returncode, out))
    except Exception as e:
        log("领取执行失败: %s" % e)


def check_once(state):
    """检测一次事件，返回是否触发了领取。"""
    uid = current_uid()
    running = process_running()
    triggered = False
    now = time.time()

    last_uid = state.get("uid")
    last_running = state.get("running")
    last_ts = state.get("last_trigger_ts", 0)

    # 事件判定
    reason = None
    is_switch = False
    if uid and uid != last_uid:
        reason = "切号/首次识别 (%s)" % (uid.split("|")[0][:8])
        is_switch = True
    elif running and not last_running:
        reason = "WorkBuddy 启动"

    if reason:
        # 切号是可靠的用户主动信号（uid 来自登录态，稳定），且签到/领取幂等，
        # 因此切号不再受全局冷却连坐——否则 30 分钟内切到新号会被旧号的领取时间挡住。
        # 仅「启动事件」保留全局冷却，防止进程反复启停导致的重复触发。
        in_cooldown = (not is_switch) and (now - last_ts) < COOLDOWN_SECONDS
        if in_cooldown:
            log("检测到事件(%s)但在冷却期内，跳过" % reason)
        else:
            run_daily(reason)
            state["last_trigger_ts"] = now
            triggered = True

    state["uid"] = uid
    state["running"] = running
    state["last_check"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if not triggered:
        save_state(state)
    return triggered


def main():
    once = "--once" in sys.argv
    state = load_state()
    log("watchdog 启动 (once=%s)" % once)
    if once:
        check_once(state)
        save_state(state)
        return
    while True:
        try:
            check_once(state)
        except Exception as e:
            log("检测循环异常: %s" % e)
        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    main()
