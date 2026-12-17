#!/bin/bash
# puti-workbuddy-score 一键安装脚本
# 把本插件复制到 WorkBuddy 本地插件市场并写入市场清单。
# 用法:  cd puti-workbuddy-score && bash install.sh
set -euo pipefail

PLUGIN_NAME="puti-workbuddy-score"
CONFIG_DIR="${WORKBUDDY_CONFIG_DIR:-$HOME/.workbuddy}"
MARKET_DIR="$CONFIG_DIR/plugins/marketplaces/workbuddy-plugins-local"
PLUGIN_DEST="$MARKET_DIR/$PLUGIN_NAME"
MANIFEST="$MARKET_DIR/.codebuddy-plugin/marketplace.json"
SRC="$(cd "$(dirname "$0")" && pwd)"

echo "== 安装 $PLUGIN_NAME =="

if [ ! -f "$SRC/.codebuddy-plugin/plugin.json" ]; then
  echo "[错误] 当前目录不是 puti-workbuddy-score 插件目录（缺 .codebuddy-plugin/plugin.json）"
  exit 1
fi

mkdir -p "$MARKET_DIR"

# 1) 复制插件文件到本地插件市场
if [ "$SRC" = "$PLUGIN_DEST" ]; then
  echo "-> 已在插件目录内，跳过复制"
else
  echo "-> 复制插件到 $PLUGIN_DEST"
  mkdir -p "$PLUGIN_DEST"
  # 白名单复制插件必需内容（不复制 .git 等无关文件）
  for item in .codebuddy-plugin ai.workbuddy skills README.md LICENSE; do
    if [ -e "$SRC/$item" ]; then
      cp -R "$SRC/$item" "$PLUGIN_DEST/"
    fi
  done
fi

# 2) 注册到本地插件市场清单
echo "-> 注册到本地插件市场"
/usr/bin/python3 - "$MANIFEST" "$PLUGIN_DEST" <<'PY'
import json, os, sys

manifest_path, plugin_dir = sys.argv[1], sys.argv[2]
meta_path = os.path.join(plugin_dir, ".codebuddy-plugin", "plugin.json")

if not os.path.isfile(meta_path):
    sys.stderr.write("错误：找不到 plugin.json\n")
    sys.exit(1)

meta = json.load(open(meta_path, encoding="utf-8"))
name = meta["name"]

data = {
    "name": "workbuddy-plugins-local",
    "description": "workbuddy-plugins-local marketplace (auto-generated)",
    "plugins": [],
}
if os.path.isfile(manifest_path):
    try:
        data = json.load(open(manifest_path, encoding="utf-8"))
    except Exception:
        pass

plugins = [p for p in data.get("plugins", []) if p.get("name") != name]
plugins.append({
    "name": name,
    "source": "./" + name,
    "description": meta.get("description", ""),
    "version": meta.get("version", "1.0.0"),
})
data["plugins"] = plugins

os.makedirs(os.path.dirname(manifest_path), exist_ok=True)
with open(manifest_path, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
print("已注册 %s @ %s" % (name, meta.get("version", "1.0.0")))
PY

echo ""
echo "== 完成 =="
echo "1. 重启 WorkBuddy 后，在插件面板中应能看到「菩提WorkBuddy积分助手」。"
echo "2. 然后对 WorkBuddy 说：帮我配置自动领积分"
echo "   即可安装常驻检测服务，之后启动/切号自动领取。"
