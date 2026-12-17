# 菩提WorkBuddy积分助手（Puti WorkBuddy Score）

一个 WorkBuddy 插件：在本机已登录的 WorkBuddy 桌面端（macOS）上自动完成**每日签到**、**连登 7/14/28 天奖励兑换**和**派猫猫旅行**，并可在 WorkBuddy 启动或切换账号时自动领积分。

无需任何 API Key —— 只读本机 WorkBuddy 登录态，全程只用 Python 标准库。

## 功能

1. **每日自动签到**：调用官方幂等签到接口，重复执行不会重复发奖。
2. **连登奖励兑换**：检查当月连续登录天数，服务端标记 `available` 时自动兑换 7 / 14 / 28 天档位奖励。
3. **派猫猫旅行闭环**：先领取上次旅行积分，再派出新的猫猫（先领后派，不丢积分）。
4. **事件驱动自动领取**：常驻 `watchdog` 检测 WorkBuddy 启动或账号 uid 变化时自动触发领取。

## 安装

### 方式一：脚本安装（推荐）

```bash
git clone https://github.com/mabingbing123/puti-workbuddy-score.git
cd puti-workbuddy-score
bash install.sh
```

安装脚本会把插件复制到 `~/.workbuddy/plugins/marketplaces/workbuddy-plugins-local/puti-workbuddy-score/` 并注册到本地插件市场。然后**重启 WorkBuddy**，在插件面板中即可看到「菩提WorkBuddy积分助手」。

### 方式二：手动安装

```bash
mkdir -p ~/.workbuddy/plugins/marketplaces/workbuddy-plugins-local
cp -R puti-workbuddy-score ~/.workbuddy/plugins/marketplaces/workbuddy-plugins-local/
```

再在 `~/.workbuddy/plugins/marketplaces/workbuddy-plugins-local/.codebuddy-plugin/marketplace.json` 的 `plugins` 数组中加入：

```json
{
  "name": "puti-workbuddy-score",
  "source": "./puti-workbuddy-score",
  "description": "WorkBuddy 积分全自动助手：签到、连登兑换、派猫猫旅行，并在启动或切换账号时自动领取。",
  "version": "1.0.0"
}
```

## 使用

装好插件、重启 WorkBuddy 后，直接对 WorkBuddy 说：

| 你说 | 效果 |
|---|---|
| 「帮我配置自动领积分」 | 一次性安装常驻检测服务，之后启动/切号自动领取 |
| 「手动签到领一次积分」 | 立即领一次，不配置自启动 |
| 「积分没自动领，帮我排查」 | 按日志定位问题 |
| 「关闭自动积分」 | 停止常驻服务（卸载见技能文档） |

详细步骤见 [`skills/puti-workbuddy-score/SKILL.md`](skills/puti-workbuddy-score/SKILL.md)。

## 前置条件

- macOS + 已登录的 WorkBuddy 桌面端（`/Applications/WorkBuddy.app`）
- 本机存在 WorkBuddy 登录态文件（`~/.workbuddy/auth/` 或 `~/Library/Application Support/CodeBuddyExtension/Data/Public/auth/`）
- 系统自带 `/usr/bin/python3`

## 包结构

```
.
├── .codebuddy-plugin/plugin.json    插件清单（Agent Plugins 1.0.0）
├── ai.workbuddy/assets/icon.svg     插件图标
├── skills/puti-workbuddy-score/
│   ├── SKILL.md                     技能说明（安装/使用/排查/卸载）
│   └── scripts/
│       ├── watchdog.py              事件检测常驻（启动/切号）
│       ├── auto_daily.py            领取编排（签到+连登+派猫猫）
│       └── vendor/buddy_station.py  登录态解密与官方接口引擎（MIT-0）
├── install.sh                       本地插件市场一键安装脚本
├── LICENSE                          MIT-0
└── README.md
```

无连接器、无命令行工具、无第三方依赖。

## 隐私与安全

- 只读本机固定路径的登录态，仅请求 WorkBuddy 官方域名。
- 不打印、不保存、不外传 accessToken / refreshToken。
- 写操作仅限官方的签到、连登兑换、旅行领取/派遣接口。

## 致谢与许可

- 本插件基于 [`opscolin/puti-workbuddy-score`](https://github.com/opscolin/puti-workbuddy-score) 与 [`totorosir-workbuddy-score`](https://github.com/totorosir/totorosir-workbuddy-score)（作者 TOTORO，MIT-0）二次开发，登录态解密引擎 `vendor/buddy_station.py` 原样内置，声明见 `skills/puti-workbuddy-score/scripts/vendor/NOTICE.md`。
- 许可证：MIT-0，见 [LICENSE](LICENSE)。
