# wechat-article-clip

iPhone 看到值得精读的公众号长文 → 复制链接 → Mac 自动识别剪贴板并抓取文章和图片存为 Markdown → 集中在 Web 端或 Obsidian 中 Read it later

![platform](https://img.shields.io/badge/platform-macOS-blue) ![runtime](https://img.shields.io/badge/runtime-Bun-black)

## 这是什么？

一个微信公众号的「Read it later」工具。

**适合这种场景：** iPhone 上刷到一篇不错的公众号长文，没时间细看，复制一下链接（不用跳转任何 app），回头在电脑上有空了再集中慢慢读。

整个操作只需要一步：**在微信里点「复制链接」**，剩下的全自动。

## 它是怎么工作的？

利用 Apple 的「通用剪贴板」（Universal Clipboard）—— 同一个 Apple ID 的 iPhone 和 Mac，蓝牙和 Wi-Fi 都开着的话，手机上复制的内容会自动同步到 Mac 的剪贴板。

```
iPhone 微信                    Mac（后台自动运行）               你来阅读
┌─────────────┐    iCloud    ┌──────────────────────┐        ┌─────────────┐
│ 复制文章链接 │ ──同步──→  │ 检测到公众号链接      │        │ Web 阅读器  │
│（一步搞定）  │            │ ↓                    │        │ 或 Obsidian │
│             │            │ 抓取正文 + 下载图片   │ ─────→ │             │
│             │            │ ↓                    │        │ 随时慢慢看  │
│             │            │ 保存为 Markdown       │        │             │
└─────────────┘            └──────────────────────┘        └─────────────┘
```

## 功能

- **一键收藏** — 微信里复制链接就行，不需要跳转任何 app，不需要任何额外操作
- **全自动抓取** — Mac 后台监听剪贴板，检测到公众号链接秒级自动抓取
- **图片离线** — 文章里的图片全部下载到本地，不怕原文被删
- **Markdown 格式** — 干净的 `.md` 文件，可以用 Obsidian、Typora 等打开
- **本地 Web 阅读器** — 浏览器打开 `http://localhost:8765`，左栏文章列表，右栏正文
- **已读管理** — 长按标题可标记已读 / 删除，像个迷你 RSS 阅读器
- **macOS 通知** — 抓取成功后弹出系统通知
- **开机自启动** — 装好就不用管了，Mac 开机自动运行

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

## 你需要什么

- **一台 Mac**（台式机 / 笔记本都行，推荐 Mac mini 常开）
- **一台 iPhone**（和 Mac 登录同一个 Apple ID）
- 就这些。其他的安装脚本会搞定

---

## 安装（5 分钟）

### 第一步：确认通用剪贴板能用

需要同时满足三个条件：

1. iPhone 和 Mac 登录 **同一个 Apple ID**
2. 两台设备都开启 **蓝牙** 和 **Wi-Fi**
3. Mac 上开启 **接力（Handoff）**：`系统设置 → 通用 → AirDrop 与接力 → 允许在这台 Mac 和 iCloud 设备之间使用接力` ✅

**怎么测试：** 在 iPhone 上随便复制一段文字，然后在 Mac 上打开备忘录按 `Cmd+V`。能粘贴出来 = 通用剪贴板正常。

### 第二步：下载项目

打开 Mac 的「终端」app（在启动台里搜索「终端」或「Terminal」）。

复制粘贴下面的命令，按回车：

```bash
git clone https://github.com/iamhej/wechat-article-clip.git
cd wechat-article-clip
```

> 没有 git？也可以点 GitHub 页面右上角绿色的「Code」→「Download ZIP」，解压后在终端里 `cd` 到解压目录。

### 第三步：一键安装

```bash
bash setup.sh
```

安装脚本会自动帮你做这些事：

1. 安装 [Bun](https://bun.sh)（一个 JavaScript 运行时，你不需要知道它是啥）
2. 安装项目依赖
3. 安装 Chromium 浏览器引擎（用来渲染公众号页面、加载懒加载的图片）
4. 配置开机自启动（两个后台服务：剪贴板监听 + Web 阅读器）

全程大约 2~5 分钟，取决于网速。

看到 `🎉 安装完成！` 就说明成功了。

### 第四步：试一下

1. 打开手机微信，随便找一篇公众号文章
2. 点右上角 `···` → **复制链接**
3. 等几秒（通用剪贴板同步 + 抓取）
4. Mac 右上角弹出通知：「公众号文章已保存」
5. 打开浏览器，访问 **http://localhost:8765**
6. 文章就在那了！

---

## 日常使用

### 收藏文章

装好之后什么都不用管。Mac 开机 → 后台自动运行 → 你在手机微信里复制公众号链接 → 自动抓取保存。

### 阅读文章

浏览器打开 `http://localhost:8765`：

| 操作 | 说明 |
|------|------|
| 点击标题 | 右栏显示文章正文 |
| 长按标题 | 弹出「标记为已读」，点击归档 |
| 底部「已读」按钮 | 查看已读存档 |
| 已读页面长按标题 | 弹出「删除」，确认后彻底删除 |

### 用 Obsidian 阅读（可选）

文章保存在 `wechat-articles/` 文件夹下：

```
wechat-articles/
├── 2026-04-18-文章标题A/
│   ├── 文章标题A.md          ← 正文
│   └── assets/
│       ├── img_00.jpg        ← 图片（本地保存）
│       └── img_01.png
├── 2026-04-18-文章标题B/
│   └── ...
```

用 Obsidian 打开 `wechat-articles` 文件夹作为 vault 就行，图片自动显示。

### 搭配 Tailscale（进阶玩法）

如果你的 Mac mini 常开，安装 [Tailscale](https://tailscale.com) 后，任何安装了 Tailscale 的设备（iPad、公司电脑、另一台手机）都可以通过内网访问 `http://<mac-tailscale-ip>:8765` 来阅读收藏的文章。

---

## 服务管理

```bash
# 查看服务是否在运行
launchctl list | grep wechat-clip

# 停止 / 重启剪贴板监听
launchctl unload ~/Library/LaunchAgents/com.wechat-clip.daemon.plist
launchctl load ~/Library/LaunchAgents/com.wechat-clip.daemon.plist

# 停止 / 重启 Web 阅读器
launchctl unload ~/Library/LaunchAgents/com.wechat-clip.server.plist
launchctl load ~/Library/LaunchAgents/com.wechat-clip.server.plist

# 手动运行（调试用，日志直接输出在终端）
bun run clip-wechat.ts
python3 server.py

# 查看日志
tail -f clip-wechat.log
tail -f server.log
```

---

## 卸载

```bash
# 停止并移除自启动
launchctl unload ~/Library/LaunchAgents/com.wechat-clip.daemon.plist
launchctl unload ~/Library/LaunchAgents/com.wechat-clip.server.plist
rm ~/Library/LaunchAgents/com.wechat-clip.daemon.plist
rm ~/Library/LaunchAgents/com.wechat-clip.server.plist

# 删除项目（包括已保存的文章）
rm -rf /path/to/wechat-article-clip
```

---

## 常见问题

### 复制链接后没反应？

1. 先确认通用剪贴板能用：iPhone 复制一段文字 → Mac 按 Cmd+V
2. 确认服务在跑：终端输入 `launchctl list | grep wechat-clip`
3. 看日志找原因：`tail -20 clip-wechat.log`

### 图片没显示？

运行 `bunx playwright install chromium` 重新安装浏览器引擎。

### 端口 8765 被占了？

```bash
PORT=9999 python3 server.py
```

### 能抓其他平台的文章吗？

目前只支持微信公众号（`mp.weixin.qq.com`）。想支持其他平台可以改 `clip-wechat.ts` 底部的 URL 匹配规则。

### 换台 Mac 怎么迁移？

新 Mac 上三行命令：

```bash
git clone https://github.com/iamhej/wechat-article-clip.git
cd wechat-article-clip
bash setup.sh
```

文章数据在本地不会自动同步。想同步可以把 `wechat-articles/` 放到 iCloud Drive / NAS，用软链接指过去。

---

## 技术栈

| 组件 | 干什么的 |
|------|----------|
| [Bun](https://bun.sh) | 运行 TypeScript 脚本 |
| [Playwright](https://playwright.dev) | 无头浏览器，渲染公众号页面、加载懒加载图片 |
| [Readability](https://github.com/mozilla/readability) | Mozilla 出品的正文提取算法（Firefox 阅读模式同款） |
| [Turndown](https://github.com/mixmark-io/turndown) | 把 HTML 转成干净的 Markdown |
| Python 3 (标准库) | Web 阅读器服务，零额外依赖 |

## License

MIT
