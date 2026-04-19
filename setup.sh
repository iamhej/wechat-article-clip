#!/bin/bash
#
# wechat-clip 一键安装脚本
# 用法: bash setup.sh
#

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo ""
echo "========================================="
echo "  📰 wechat-clip 安装脚本"
echo "========================================="
echo ""

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
PLIST_DIR="$HOME/Library/LaunchAgents"

# ---- 1. 检查 bun ----
echo -n "检查 bun ... "
if command -v bun &>/dev/null; then
    BUN_PATH="$(command -v bun)"
    echo -e "${GREEN}✅ 已安装${NC} ($BUN_PATH)"
else
    echo -e "${YELLOW}未安装，正在安装...${NC}"
    curl -fsSL https://bun.sh/install | bash
    export BUN_INSTALL="$HOME/.bun"
    export PATH="$BUN_INSTALL/bin:$PATH"
    BUN_PATH="$(command -v bun)"
    echo -e "${GREEN}✅ 安装完成${NC}"
fi

# ---- 2. 安装依赖 ----
echo ""
echo "安装项目依赖..."
cd "$PROJECT_DIR"
bun install
echo -e "${GREEN}✅ 依赖安装完成${NC}"

# ---- 3. 安装 Playwright 浏览器 ----
echo ""
echo "安装 Playwright Chromium（用于抓取文章，可能需要几分钟）..."
bunx playwright install chromium
echo -e "${GREEN}✅ Playwright 安装完成${NC}"

# ---- 4. 创建 LaunchAgent — 剪贴板监听 ----
echo ""
echo "配置开机自启动..."

mkdir -p "$PLIST_DIR"

cat > "$PLIST_DIR/com.wechat-clip.daemon.plist" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.wechat-clip.daemon</string>

    <key>ProgramArguments</key>
    <array>
        <string>${BUN_PATH}</string>
        <string>run</string>
        <string>clip-wechat.ts</string>
    </array>

    <key>WorkingDirectory</key>
    <string>${PROJECT_DIR}</string>

    <key>RunAtLoad</key>
    <true/>

    <key>KeepAlive</key>
    <true/>

    <key>StandardOutPath</key>
    <string>${PROJECT_DIR}/clip-wechat.log</string>

    <key>StandardErrorPath</key>
    <string>${PROJECT_DIR}/clip-wechat.err.log</string>

    <key>ProcessType</key>
    <string>Background</string>
</dict>
</plist>
EOF

# ---- 5. 创建 LaunchAgent — Web 阅读器 ----
cat > "$PLIST_DIR/com.wechat-clip.server.plist" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.wechat-clip.server</string>

    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/python3</string>
        <string>${PROJECT_DIR}/server.py</string>
    </array>

    <key>WorkingDirectory</key>
    <string>${PROJECT_DIR}</string>

    <key>RunAtLoad</key>
    <true/>

    <key>KeepAlive</key>
    <true/>

    <key>StandardOutPath</key>
    <string>${PROJECT_DIR}/server.log</string>

    <key>StandardErrorPath</key>
    <string>${PROJECT_DIR}/server.err.log</string>

    <key>ProcessType</key>
    <string>Background</string>
</dict>
</plist>
EOF

# 卸载旧的（如果存在），再加载新的
launchctl unload "$PLIST_DIR/com.wechat-clip.daemon.plist" 2>/dev/null || true
launchctl unload "$PLIST_DIR/com.wechat-clip.server.plist" 2>/dev/null || true
launchctl load "$PLIST_DIR/com.wechat-clip.daemon.plist"
launchctl load "$PLIST_DIR/com.wechat-clip.server.plist"

echo -e "${GREEN}✅ 开机自启动已配置${NC}"

# ---- 完成 ----
echo ""
echo "========================================="
echo -e "  ${GREEN}🎉 安装完成！${NC}"
echo "========================================="
echo ""
echo "  剪贴板监听: 已在后台运行"
echo "  阅读器地址: http://localhost:8765"
echo ""
echo "  用法: 在手机微信里复制一篇公众号文章链接"
echo "  通用剪贴板同步后，Mac 会自动抓取并保存"
echo ""
echo "  日志文件:"
echo "    ${PROJECT_DIR}/clip-wechat.log"
echo "    ${PROJECT_DIR}/server.log"
echo ""
