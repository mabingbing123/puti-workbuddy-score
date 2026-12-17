---
name: puti-workbuddy-score
description: 当用户想配置或运行 WorkBuddy 积分自动领取时使用。典型说法：「帮我配置自动领积分」「开启自动签到/切号自动领积分」「设置 WorkBuddy 启动自动领积分」「手动签到领积分」「连登兑换 7/14/28 天奖励」「派猫猫旅行」「积分没自动领，帮我排查」「关闭/卸载自动积分」。依赖本机已登录的 WorkBuddy 桌面端（macOS），无需任何 API Key。
---

# 菩提WorkBuddy积分助手

在本机已登录的 WorkBuddy 桌面端（macOS）上，自动完成三件事，并可在「App 启动」「切换账号」时自动触发：

1. **每日签到**（幂等，重复执行不重复发积分）
2. **连登兑换**：连续登录 7 / 14 / 28 天档位，服务端标记可用时自动兑换
3. **派猫猫旅行**：先领取上次旅行积分，再派出新的猫猫

包内脚本位于本技能目录 `scripts/`（`watchdog.py` 事件检测常驻 + `auto_daily.py` 领取编排 + `vendor/buddy_station.py` 登录态解密引擎）。全部为 Python 标准库实现，无需安装第三方依赖；只读本机登录态，仅请求 WorkBuddy 官方域名，不打印、不外传任何 token。

## 前置条件（先确认，不满足则告知用户）

- 系统为 macOS，且已安装并登录 WorkBuddy 桌面端（App 路径 `/Applications/WorkBuddy.app`）。
- 本机存在登录态文件：`~/.workbuddy/auth/workbuddy-desktop.info` 或 `~/Library/Application Support/CodeBuddyExtension/Data/Public/auth/workbuddy-desktop*.info`。
- 有 `/usr/bin/python3`（macOS 自带或用 Xcode Command Line Tools）。

若前置条件不满足，停止安装并说明缺什么，不要强行继续。

## 一、手动领取（立即执行一次，不涉及自启动）

用户说「手动签到」「现在领一次积分」时：

```bash
cd <技能目录>/scripts && /usr/bin/python3 auto_daily.py --mode daily
```

- `--mode daily` = 签到 + 连登兑换 + 旅行（先领后派），早间用。
- `--mode collect` = 连登兑换 + 旅行（仅领取，不派遣），下午用。
- 加 `--json` 可输出机器可读结果。

把输出里的签到、连登、旅行三项状态简明汇报给用户。领取脚本幂等，重复执行安全。

## 二、配置「启动/切号自动领取」（一次性安装）

用户说「配置自动领积分」「启动或切号自动领」时，按以下步骤。**所有路径用变量计算，不要硬编码用户名。**

### 步骤 1：确定脚本常驻目录（关键，避免 macOS TCC 拦截）

macOS 隐私规则（TCC）会阻止 launchd 拉起的进程读取 `~/Documents` 下的文件。因此**不要把脚本留在插件安装目录或 Documents**，必须复制到 `~/.workbuddy/` 下：

```bash
SKILL_SCRIPTS="<技能目录>/scripts"
RUN_DIR="$HOME/.workbuddy/points-watchdog/scripts"
mkdir -p "$RUN_DIR/vendor"
cp "$SKILL_SCRIPTS/watchdog.py" "$SKILL_SCRIPTS/auto_daily.py" "$RUN_DIR/"
cp "$SKILL_SCRIPTS/vendor/buddy_station.py" "$SKILL_SCRIPTS/vendor/NOTICE.md" "$RUN_DIR/vendor/"
```

其中「技能目录」是本技能 `SKILL.md` 所在目录的绝对路径。

### 步骤 2：注册 launchd 常驻服务

在 `~/Library/LaunchAgents/local.workbuddy-points-watchdog.plist` 写入服务定义。**ProgramArguments 和日志路径里的 `$HOME` 要替换成实际绝对路径**（launchd 不展开 `~`）：

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>local.workbuddy-points-watchdog</string>
  <key>ProgramArguments</key>
  <array>
    <string>/usr/bin/python3</string>
    <string>【HOME绝对路径】/.workbuddy/points-watchdog/scripts/watchdog.py</string>
  </array>
  <key>EnvironmentVariables</key>
  <dict>
    <key>HOME</key><string>【HOME绝对路径】</string>
    <key>PATH</key><string>/usr/bin:/bin:/usr/sbin:/sbin</string>
  </dict>
  <key>LimitLoadToSessionType</key><string>Aqua</string>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>ProcessType</key><string>Interactive</string>
  <key>ThrottleInterval</key><integer>20</integer>
  <key>StandardOutPath</key><string>【HOME绝对路径】/.workbuddy/points-watchdog/scripts/watchdog.launchd.out.log</string>
  <key>StandardErrorPath</key><string>【HOME绝对路径】/.workbuddy/points-watchdog/scripts/watchdog.launchd.err.log</string>
</dict>
</plist>
```

加载服务：

```bash
launchctl bootstrap gui/$(id -u) "$HOME/Library/LaunchAgents/local.workbuddy-points-watchdog.plist"
```

### 步骤 3：验证

```bash
launchctl list | grep local.workbuddy-points-watchdog      # 有 PID 表示运行中
cat "$HOME/.workbuddy/points-watchdog/scripts/watchdog.launchd.err.log"   # 应为空
tail -n 10 "$HOME/.workbuddy/points-watchdog/scripts/watchdog.log"
```

err 日志出现 `Operation not permitted` 说明脚本仍在受 TCC 保护的目录（回到步骤 1 确认 `RUN_DIR` 在 `~/.workbuddy/` 下）。

告知用户：配置完成，今后 WorkBuddy 启动、或切换到不同账号时会自动领积分；首次启用会立即检测当前账号。

## 三、排查「切号/启动没自动领积分」

按顺序看日志定位，日志文件 `$HOME/.workbuddy/points-watchdog/scripts/watchdog.log`：

1. **有「检测到事件…但在冷却期内，跳过」** → 检测正常。当前版本切号事件已不受全局冷却限制，若仍出现，说明运行的是旧版 `watchdog.py`，用步骤 1 重新复制脚本并 `bootout` + `bootstrap` 重启服务。
2. **只有「watchdog 启动」没有后续** → 表示该时段确实无事件（uid 未变、进程未重启），属正常；或常驻服务没运行，回到步骤 2 检查 `launchctl list`。
3. **err 日志有 `Operation not permitted`** → TCC 拦截，脚本目录不对，回到步骤 1。

常用命令：

```bash
# 重启服务（改过脚本后必须做）
launchctl bootout gui/$(id -u)/local.workbuddy-points-watchdog 2>/dev/null
launchctl bootstrap gui/$(id -u) "$HOME/Library/LaunchAgents/local.workbuddy-points-watchdog.plist"

# 手动单次检测一次（验证事件判定）
cd "$HOME/.workbuddy/points-watchdog/scripts" && /usr/bin/python3 watchdog.py --once
```

注意：常驻进程把状态保存在内存并定期写回 `watchdog_state.json`，直接改这个 json 去「模拟切号」不会生效，也不建议这么做。

## 四、关闭 / 卸载

用户说「关闭自动积分」「卸载」时：

```bash
launchctl bootout gui/$(id -u)/local.workbuddy-points-watchdog 2>/dev/null
# 如需彻底删除：
# rm -f "$HOME/Library/LaunchAgents/local.workbuddy-points-watchdog.plist"
# 删除脚本目录前先向用户确认
```

只停止不删除时用 bootout 即可；删除 plist 和脚本目录属于不可逆操作，执行前先征得用户同意。

## 边界说明

- 签到和领取接口幂等；重复触发不会重复发放积分，但会多打几次官方接口，故事件检测做了去重（切号绕过冷却、启动事件保留 30 分钟冷却）。
- 若登录态里没有可派出的猫猫（`no active buddy`）或连登档位未解锁，属账号数据状态，非脚本故障，如实汇报即可。
- 全程不需要用户填写 API Key；任何要求提供 token / 密码的情况都应停止并告知用户。
