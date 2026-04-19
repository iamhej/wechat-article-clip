# wechat-clip

手机复制公众号链接 → Mac 自动抓取文章 + 图片 → 本地网页阅读

利用 Apple 的「通用剪贴板」（Universal Clipboard），在 iPhone 上复制微信公众号文章链接后，Mac 自动检测到链接，抓取文章正文和图片，保存为 Markdown，并提供一个本地网页阅读器。

![demo](https://img.shields.io/badge/platform-macOS-blue) ![demo](https://img.shields.io/badge/runtime-Bun-black)

## 它能做什么？

1. **自动抓取** — 手机微信里复制公众号链接，Mac 自动抓取文章正文
2. **图片保存** — 文章里的图片全部下载到本地，不怕原文删除
3. **Markdown 格式** — 保存为 `.md` 文件，可以用 Obsidian、Typora 等打开
4. **本地网页阅读器** — 浏览器打开 `http://localhost:8765`，左栏文章列表，右栏正文
5. **已读管理** — 长按标题可标记已读/删除，像个迷你 RSS 阅读器
6. **macOS 通知** — 抓取成功后弹出系统通知

## 效果预览

```
待读页面 (http://localhost:8765)
┌──────────────────┬─────────────────────────────────┐
│ 待读 (12)        │                                 │
│                  │  # 文章标题                      │
│ ▸ 文章标题 A     │                                 │
│   2026-04-18     │  > 公众号: xxx                   │
│                  │  > 发布时间: 2026-04-18          │
│   文章标题 B     │                                 │
│   2026-04-18     │  正文内容...                     │
│                  │  [图片正常显示]                   │
│   文章标题 C     │                                 │
│   2026-04-17     │                                 │
│                  │                                 │
│ ┌──────────┐    │                                 │
│ │   已读   │    │                                 │
│ └──────────┘    │                                 │
└──────────────────┴─────────────────────────────────┘
```

---

## 前提条件

- **Mac**（macOS 系统，因为用到了 `pbpaste` 和 LaunchAgent）
- **iPhone + Mac 同一个 Apple ID**（用于通用剪贴板）
- **Python 3**（macOS 自带）

不需要提前安装其他东西，安装脚本会自动处理。

---

## 快速开始

### 第一步：确认通用剪贴板可用

通用剪贴板需要同时满足：

- iPhone 和 Mac 登录 **同一个 Apple ID**
- 两台设备都开启 **蓝牙** 和 **Wi-Fi**
- Mac 上开启 **接力（Handoff）**：`系统设置 → 通用 → AirDrop 与接力 → 允许在这台 Mac 和 iCloud 设备之间使用接力` ✅

**测试方法：** 在 iPhone 上随便复制一段文字，然后在 Mac 上按 `Cmd+V` 看能不能粘贴出来。能粘贴 = 通用剪贴板正常。

### 第二步：下载项目

打开 Mac 的「终端」app（在启动台搜索"终端"）：

```bash
# 方法一：用 git clone（如果你装了 git）
git clone https://github.com/你的用户名/wechat-clip.git
cd wechat-clip

# 方法二：直接下载 zip，解压后进入目录
cd ~/Downloads/wechat-clip
```

### 第三步：一键安装

在终端里运行：

```bash
bash setup.sh
```

安装脚本会自动：

1. 检查并安装 [Bun](https://bun.sh)（一个 JavaScript 运行时，类似 Node.js 但更快）
2. 安装项目依赖
3. 安装 Playwright Chromium（用于渲染公众号页面，抓取懒加载的图片）
4. 配置开机自启动（两个后台服务自动运行）

全程大约 2~5 分钟，取决于网速。

看到 `🎉 安装完成！` 就说明成功了。

### 第四步：开始使用

1. 打开手机微信
2. 找到一篇公众号文章
3. **长按文章标题** → 点「复制链接」
4. 等几秒钟（通用剪贴板同步 + 文章抓取）
5. Mac 右上角会弹出通知："公众号文章已保存"
6. 打开浏览器访问 **http://localhost:8765**

---

## 日常使用

### 抓取文章

不需要任何操作，只要 Mac 开机就行。后台服务会自动运行，检测到公众号链接就抓取。

### 阅读文章

浏览器打开 `http://localhost:8765`：

- **左栏** — 文章列表，按保存时间倒序
- **右栏** — 点击标题查看正文
- **长按标题** → 弹出「标记为已读」，点击归档
- 底部「已读」按钮 → 查看已读文章，长按可删除

### 用 Obsidian 阅读（可选）

文章保存在项目目录下的 `wechat-articles/` 文件夹，每篇文章一个子目录：

```
wechat-articles/
├── 2026-04-18-文章标题A/
│   ├── 文章标题A.md        ← Markdown 正文
│   └── assets/
│       ├── img_00.jpg      ← 文章图片
│       └── img_01.png
├── 2026-04-18-文章标题B/
│   ├── 文章标题B.md
│   └── assets/
│       └── img_00.jpg
```

用 Obsidian 打开 `wechat-articles` 文件夹作为 vault，图片会自动显示。

---

## 手动控制服务

```bash
# 查看服务是否在运行
launchctl list | grep wechat-clip

# 停止剪贴板监听
launchctl unload ~/Library/LaunchAgents/com.wechat-clip.daemon.plist

# 重新启动剪贴板监听
launchctl load ~/Library/LaunchAgents/com.wechat-clip.daemon.plist

# 停止阅读器服务
launchctl unload ~/Library/LaunchAgents/com.wechat-clip.server.plist

# 重新启动阅读器服务
launchctl load ~/Library/LaunchAgents/com.wechat-clip.server.plist

# 手动运行（调试用，会在终端显示日志）
bun run clip-wechat.ts
python3 server.py
```

---

## 查看日志

```bash
# 剪贴板监听日志
tail -f clip-wechat.log

# 阅读器日志
tail -f server.log
```

---

## 完全卸载

```bash
# 停止并移除自启动
launchctl unload ~/Library/LaunchAgents/com.wechat-clip.daemon.plist
launchctl unload ~/Library/LaunchAgents/com.wechat-clip.server.plist
rm ~/Library/LaunchAgents/com.wechat-clip.daemon.plist
rm ~/Library/LaunchAgents/com.wechat-clip.server.plist

# 删除项目目录（包括已保存的文章）
rm -rf /path/to/wechat-clip
```

---

## 常见问题

### Q: 复制链接后没有抓取？

1. 确认通用剪贴板可用（手机复制文字，Mac 按 Cmd+V 测试）
2. 确认服务在运行：`launchctl list | grep wechat-clip`
3. 查看日志：`tail -20 clip-wechat.log`

### Q: 文章图片没有显示？

Playwright 需要 Chromium 浏览器。运行 `bunx playwright install chromium` 重新安装。

### Q: 端口 8765 被占用？

修改 `server.py` 里的 `PORT` 变量，或者用环境变量：

```bash
PORT=9999 python3 server.py
```

### Q: 能抓取其他平台的文章吗？

目前只支持微信公众号（`mp.weixin.qq.com`）。链接匹配规则在 `clip-wechat.ts` 底部的正则表达式，可以自行修改。

### Q: 在另一台 Mac 上使用？

只要满足：
1. 同一个 Apple ID，开启通用剪贴板
2. clone 这个项目，运行 `bash setup.sh`

就可以了。文章数据保存在本地，不会自动同步。如果需要同步文章，可以把 `wechat-articles/` 放到 iCloud Drive 或者 Synology NAS 上，然后用软链接指过去。

---

## 技术栈

| 组件 | 用途 |
|------|------|
| [Bun](https://bun.sh) | TypeScript 运行时 |
| [Playwright](https://playwright.dev) | 无头浏览器，渲染公众号页面 |
| [Readability](https://github.com/mozilla/readability) | Mozilla 的正文提取算法 |
| [Turndown](https://github.com/mixmark-io/turndown) | HTML → Markdown 转换 |
| Python 3 (stdlib) | Web 阅读器，零依赖 |

---

## License

MIT
