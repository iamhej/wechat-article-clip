#!/usr/bin/env python3
"""
微信公众号文章本地阅读器

启动: python3 server.py
打开: http://localhost:8765
"""
import http.server
import socketserver
import os
import re
import html
import json
import socket
import shutil
from urllib.parse import urlparse, unquote, parse_qs

WECHAT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wechat-articles")
WECHAT_READ_DIR = os.path.join(WECHAT_DIR, ".read")
PORT = int(os.environ.get("PORT", 8765))
HOST = "0.0.0.0"


def md_to_html(text: str) -> str:
    text = text.replace("\r\n", "\n")
    lines = text.split("\n")
    out = []
    in_code_fence = False
    list_stack = []
    para_buf = []

    def flush_para():
        if para_buf:
            joined = " ".join(para_buf).strip()
            if joined:
                out.append(f"<p>{inline(joined)}</p>")
            para_buf.clear()

    def close_lists(to_depth=0):
        while len(list_stack) > to_depth:
            tag = list_stack.pop()
            out.append(f"</{tag}>")

    def inline(s: str) -> str:
        s = html.escape(s, quote=False)
        s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<em>\1</em>", s)
        s = re.sub(
            r"!\[([^\]]*)\]\(([^)]+)\)",
            lambda m: f'<img src="{html.escape(m.group(2))}" alt="{m.group(1)}" />',
            s,
        )
        s = re.sub(
            r"\[([^\]]+)\]\(([^)]+)\)",
            lambda m: f'<a href="{html.escape(m.group(2))}">{m.group(1)}</a>',
            s,
        )
        return s

    for raw in lines:
        line = raw.rstrip()

        if line.startswith("```"):
            flush_para()
            close_lists()
            if in_code_fence:
                out.append("</code></pre>")
                in_code_fence = False
            else:
                out.append("<pre><code>")
                in_code_fence = True
            continue
        if in_code_fence:
            out.append(html.escape(raw))
            continue

        if re.match(r"^-{3,}\s*$", line) or re.match(r"^\*{3,}\s*$", line):
            flush_para()
            close_lists()
            out.append("<hr/>")
            continue

        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            flush_para()
            close_lists()
            level = len(m.group(1))
            out.append(f"<h{level}>{inline(m.group(2))}</h{level}>")
            continue

        if line.startswith("> "):
            flush_para()
            close_lists()
            out.append(f"<blockquote>{inline(line[2:])}</blockquote>")
            continue

        m = re.match(r"^(\s*)[-*]\s+(.*)$", line)
        if m:
            flush_para()
            if not list_stack or list_stack[-1] != "ul":
                close_lists()
                out.append("<ul>")
                list_stack.append("ul")
            out.append(f"<li>{inline(m.group(2))}</li>")
            continue

        m = re.match(r"^(\s*)(\d+)\.\s+(.*)$", line)
        if m:
            flush_para()
            if not list_stack or list_stack[-1] != "ol":
                close_lists()
                out.append("<ol>")
                list_stack.append("ol")
            out.append(f"<li>{inline(m.group(3))}</li>")
            continue

        if not line.strip():
            flush_para()
            close_lists()
            continue

        if list_stack:
            close_lists()
        para_buf.append(line)

    flush_para()
    close_lists()
    if in_code_fence:
        out.append("</code></pre>")

    return "\n".join(out)


PAGE_CSS = """
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; height: 100%%; font-family: -apple-system, "PingFang SC", "Helvetica Neue", Helvetica, Arial, sans-serif; color: #2d2d2d; background: #faf9f6; }
#app { display: flex; height: 100vh; }
#sidebar {
    width: 280px; flex-shrink: 0; background: #efede6;
    border-right: 1px solid #d8d6cf; display: flex; flex-direction: column;
}
.sidebar-header {
    padding: 16px 16px 12px; font-size: 14px;
    text-transform: uppercase; letter-spacing: 0.08em;
    color: #7a776c; font-weight: 600;
}
.article-list { flex: 1; overflow-y: auto; list-style: none; padding: 0; margin: 0; }
.article-list li {
    padding: 12px 16px; cursor: pointer; font-size: 14px;
    color: #4a4840; border-left: 3px solid transparent;
    transition: background 0.15s, border-color 0.15s; line-height: 1.5;
    position: relative; user-select: none; -webkit-user-select: none;
}
.article-list li:hover { background: #e5e2d8; }
.article-list li.active { background: #e0dccf; border-left-color: #8a7e55; color: #2d2b22; font-weight: 500; }
.item-date { font-size: 12px; color: #9a978c; margin-top: 2px; }
.sidebar-bottom {
    padding: 12px 16px; border-top: 1px solid #d8d6cf;
    flex-shrink: 0;
}
.sidebar-bottom a {
    display: block; text-align: center; padding: 8px;
    background: #e0dccf; border-radius: 6px; color: #4a4840;
    text-decoration: none; font-size: 14px; font-weight: 500;
    transition: background 0.15s;
}
.sidebar-bottom a:hover { background: #d5d0c2; }
#content { flex: 1; overflow-y: auto; padding: 48px 64px; }
.inner { max-width: 720px; margin: 0 auto; line-height: 1.8; font-size: 15px; }
.inner h1 { font-size: 24px; margin-top: 0; border-bottom: 2px solid #e0dccf; padding-bottom: 8px; margin-bottom: 24px; }
.inner h2 { font-size: 20px; margin-top: 28px; color: #4a4840; }
.inner h3 { font-size: 17px; margin-top: 24px; color: #5a574c; }
.inner p { margin: 12px 0; }
.inner strong { color: #1a1a1a; }
.inner blockquote { border-left: 4px solid #c2b68a; background: #f5f2e6; margin: 16px 0; padding: 10px 18px; color: #4a4840; font-style: italic; }
.inner img { max-width: 100%%; height: auto; border-radius: 6px; margin: 16px 0; display: block; }
.inner ul, .inner ol { padding-left: 24px; }
.inner li { margin: 4px 0; }
.inner code { background: #ede9dc; padding: 2px 6px; border-radius: 3px; font-size: 0.92em; font-family: "SF Mono", Consolas, monospace; }
.inner pre { background: #f1ede0; padding: 12px 16px; border-radius: 6px; overflow-x: auto; }
.inner pre code { background: transparent; padding: 0; }
.inner hr { border: none; border-top: 1px solid #d8d6cf; margin: 28px 0; }
.inner a { color: #6b5e3a; text-decoration: none; }
.inner a:hover { text-decoration: underline; }
.empty { color: #9a978c; font-style: italic; text-align: center; margin-top: 40vh; }
.popup {
    position: fixed; padding: 8px 16px; background: #fff;
    border: 1px solid #d8d6cf; border-radius: 6px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.15); cursor: pointer;
    font-size: 14px; color: #4a4840; z-index: 100;
    user-select: none; -webkit-user-select: none;
}
.popup:hover { background: #f5f2e6; }
.count-badge {
    display: inline-block; background: #c2b68a; color: #fff;
    border-radius: 10px; padding: 0 8px; font-size: 12px;
    margin-left: 8px; vertical-align: middle;
}
@media (max-width: 720px) { #sidebar { width: 200px; } #content { padding: 24px; } }
"""

UNREAD_HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>公众号文章 - 待读</title>
<style>%s</style>
</head>
<body>
<div id="app">
    <aside id="sidebar">
        <div class="sidebar-header">待读 <span class="count-badge" id="count"></span></div>
        <ul class="article-list" id="filelist"></ul>
        <div class="sidebar-bottom"><a href="/read">已读</a></div>
    </aside>
    <main id="content">
        <div class="inner" id="inner">
            <p class="empty">← 选择一篇文章阅读</p>
        </div>
    </main>
</div>
<div class="popup" id="popup" style="display:none">标记为已读</div>
<script>
let pressTimer = null;
let popupSlug = null;

function escHtml(s) {
    const d = document.createElement('div'); d.textContent = s; return d.innerHTML;
}

async function loadList() {
    const r = await fetch("/api/list");
    const articles = await r.json();
    document.getElementById("count").textContent = articles.length;
    const ul = document.getElementById("filelist");
    ul.innerHTML = "";
    articles.forEach(a => {
        const li = document.createElement("li");
        li.innerHTML = '<div>' + escHtml(a.title) + '</div><div class="item-date">' + a.date + '</div>';
        li.dataset.slug = a.slug;
        li.addEventListener("click", () => loadArticle(a.slug, li));
        li.addEventListener("mousedown", e => startPress(e, a.slug));
        li.addEventListener("mouseup", cancelPress);
        li.addEventListener("mouseleave", cancelPress);
        li.addEventListener("touchstart", e => startPress(e, a.slug), {passive: true});
        li.addEventListener("touchend", cancelPress);
        li.addEventListener("touchmove", cancelPress);
        ul.appendChild(li);
    });
}

function startPress(e, slug) {
    cancelPress();
    pressTimer = setTimeout(() => {
        const px = e.clientX || (e.touches && e.touches[0].clientX) || 100;
        const py = e.clientY || (e.touches && e.touches[0].clientY) || 100;
        showPopup(px, py, slug);
    }, 500);
}

function cancelPress() {
    if (pressTimer) { clearTimeout(pressTimer); pressTimer = null; }
}

function showPopup(x, y, slug) {
    const popup = document.getElementById("popup");
    popup.style.left = x + "px";
    popup.style.top = y + "px";
    popup.style.display = "block";
    popupSlug = slug;
}

document.addEventListener("click", e => {
    const popup = document.getElementById("popup");
    if (popup.style.display === "block" && e.target === popup) {
        markRead(popupSlug);
    }
    popup.style.display = "none";
    popupSlug = null;
});

async function markRead(slug) {
    await fetch("/api/mark-read", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({slug: slug})
    });
    document.getElementById("inner").innerHTML = '<p class="empty">← 选择一篇文章阅读</p>';
    loadList();
}

async function loadArticle(slug, liEl) {
    document.querySelectorAll(".article-list li").forEach(l => l.classList.remove("active"));
    if (liEl) liEl.classList.add("active");
    const r = await fetch("/api/article?slug=" + encodeURIComponent(slug));
    const h = await r.text();
    document.getElementById("inner").innerHTML = h;
    document.getElementById("content").scrollTop = 0;
}

loadList();
</script>
</body>
</html>
""" % PAGE_CSS

READ_HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>公众号文章 - 已读</title>
<style>%s</style>
</head>
<body>
<div id="app">
    <aside id="sidebar">
        <div class="sidebar-header">已读</div>
        <ul class="article-list" id="filelist"></ul>
        <div class="sidebar-bottom"><a href="/">待读</a></div>
    </aside>
    <main id="content">
        <div class="inner" id="inner">
            <p class="empty">← 选择一篇文章阅读</p>
        </div>
    </main>
</div>
<div class="popup" id="popup" style="display:none;color:#a04040">删除</div>
<script>
let pressTimer = null;
let popupSlug = null;

function escHtml(s) {
    const d = document.createElement('div'); d.textContent = s; return d.innerHTML;
}

async function loadList() {
    const r = await fetch("/api/list?status=read");
    const articles = await r.json();
    const ul = document.getElementById("filelist");
    ul.innerHTML = "";
    if (articles.length === 0) {
        ul.innerHTML = '<li style="color:#9a978c;cursor:default;border:none">暂无已读文章</li>';
        return;
    }
    articles.forEach(a => {
        const li = document.createElement("li");
        li.innerHTML = '<div>' + escHtml(a.title) + '</div><div class="item-date">' + a.date + '</div>';
        li.dataset.slug = a.slug;
        li.addEventListener("click", () => loadArticle(a.slug, li));
        li.addEventListener("mousedown", e => startPress(e, a.slug));
        li.addEventListener("mouseup", cancelPress);
        li.addEventListener("mouseleave", cancelPress);
        li.addEventListener("touchstart", e => startPress(e, a.slug), {passive: true});
        li.addEventListener("touchend", cancelPress);
        li.addEventListener("touchmove", cancelPress);
        ul.appendChild(li);
    });
}

function startPress(e, slug) {
    cancelPress();
    pressTimer = setTimeout(() => {
        const px = e.clientX || (e.touches && e.touches[0].clientX) || 100;
        const py = e.clientY || (e.touches && e.touches[0].clientY) || 100;
        showPopup(px, py, slug);
    }, 500);
}

function cancelPress() {
    if (pressTimer) { clearTimeout(pressTimer); pressTimer = null; }
}

function showPopup(x, y, slug) {
    const popup = document.getElementById("popup");
    popup.style.left = x + "px";
    popup.style.top = y + "px";
    popup.style.display = "block";
    popupSlug = slug;
}

document.addEventListener("click", e => {
    const popup = document.getElementById("popup");
    if (popup.style.display === "block" && e.target === popup) {
        if (confirm("确定要删除这篇文章吗？")) {
            deleteArticle(popupSlug);
        }
    }
    popup.style.display = "none";
    popupSlug = null;
});

async function deleteArticle(slug) {
    await fetch("/api/delete", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({slug: slug})
    });
    document.getElementById("inner").innerHTML = '<p class="empty">← 选择一篇文章阅读</p>';
    loadList();
}

async function loadArticle(slug, liEl) {
    document.querySelectorAll(".article-list li").forEach(l => l.classList.remove("active"));
    if (liEl) liEl.classList.add("active");
    const r = await fetch("/api/article?slug=" + encodeURIComponent(slug) + "&status=read");
    const h = await r.text();
    document.getElementById("inner").innerHTML = h;
    document.getElementById("content").scrollTop = 0;
}

loadList();
</script>
</body>
</html>
""" % PAGE_CSS


def list_wechat_articles(status="unread"):
    base = WECHAT_READ_DIR if status == "read" else WECHAT_DIR
    if not os.path.isdir(base):
        return []
    articles = []
    for dirname in os.listdir(base):
        if dirname.startswith("."):
            continue
        dirpath = os.path.join(base, dirname)
        if not os.path.isdir(dirpath):
            continue
        md_files = [f for f in os.listdir(dirpath) if f.endswith(".md")]
        if not md_files:
            continue
        md_path = os.path.join(dirpath, md_files[0])
        with open(md_path, encoding="utf-8") as f:
            content = f.read(500)
        title_m = re.search(r"^# (.+)$", content, re.MULTILINE)
        time_m = re.search(r"> 保存时间: (.+)$", content, re.MULTILINE)
        title = title_m.group(1) if title_m else md_files[0].replace(".md", "")
        saved = time_m.group(1) if time_m else ""
        mtime = os.path.getmtime(md_path)
        if saved:
            try:
                from datetime import datetime
                mtime = datetime.fromisoformat(saved.replace("Z", "+00:00")).timestamp()
            except Exception:
                pass
        articles.append({"slug": dirname, "title": title, "date": saved[:10] if saved else "", "mtime": mtime})
    articles.sort(key=lambda a: a["mtime"], reverse=True)
    for a in articles:
        del a["mtime"]
    return articles


def render_wechat_article(slug, status="unread"):
    if "/" in slug or "\\" in slug or ".." in slug:
        return None
    base = WECHAT_READ_DIR if status == "read" else WECHAT_DIR
    dirpath = os.path.join(base, slug)
    if not os.path.isdir(dirpath):
        return None
    md_files = [f for f in os.listdir(dirpath) if f.endswith(".md")]
    if not md_files:
        return None
    with open(os.path.join(dirpath, md_files[0]), encoding="utf-8") as f:
        content = f.read()
    meta_lines = []
    for field in ["公众号", "作者", "发布时间", "来源"]:
        m_field = re.search(rf"^> {field}: (.+)$", content, re.MULTILINE)
        if m_field:
            val = html.escape(m_field.group(1))
            if field == "来源" and m_field.group(1).startswith("http"):
                val = f'<a href="{html.escape(m_field.group(1))}" target="_blank" style="color:#6b5e3a">{val}</a>'
            meta_lines.append(f"<b>{field}:</b> {val}")
    meta_html = ""
    if meta_lines:
        meta_html = '<div style="background:#f5f2e6;padding:10px 16px;border-radius:6px;margin-bottom:20px;font-size:13px;color:#6a6658;line-height:1.8">' + "<br>".join(meta_lines) + '</div>'
    content = re.sub(r"^> (公众号|作者|发布时间|来源|保存时间|AI 生成判断): .+$", "", content, flags=re.MULTILINE)
    asset_prefix = "/assets-read" if status == "read" else "/assets"
    content = re.sub(
        r"!\[([^\]]*)\]\(assets/([^)]+)\)",
        lambda m: f'![{m.group(1)}]({asset_prefix}/{slug}/{m.group(2)})',
        content,
    )
    rendered = md_to_html(content)
    if meta_html:
        rendered = rendered.replace("</h1>", "</h1>\n" + meta_html, 1)
    return rendered


def mark_article_read(slug):
    if "/" in slug or "\\" in slug or ".." in slug:
        return False
    src = os.path.join(WECHAT_DIR, slug)
    if not os.path.isdir(src):
        return False
    os.makedirs(WECHAT_READ_DIR, exist_ok=True)
    dst = os.path.join(WECHAT_READ_DIR, slug)
    shutil.move(src, dst)
    return True


def delete_article(slug):
    if "/" in slug or "\\" in slug or ".." in slug:
        return False
    dirpath = os.path.join(WECHAT_READ_DIR, slug)
    if not os.path.isdir(dirpath):
        return False
    shutil.rmtree(dirpath)
    return True


def serve_asset(slug, filename, read=False):
    if "/" in slug or "\\" in slug or ".." in slug:
        return None, None
    if "/" in filename or "\\" in filename or ".." in filename:
        return None, None
    base = WECHAT_READ_DIR if read else WECHAT_DIR
    filepath = os.path.join(base, slug, "assets", filename)
    if not os.path.isfile(filepath):
        return None, None
    ext = os.path.splitext(filename)[1].lower()
    mime_map = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                ".gif": "image/gif", ".webp": "image/webp", ".svg": "image/svg+xml"}
    mime = mime_map.get(ext, "application/octet-stream")
    with open(filepath, "rb") as f:
        data = f.read()
    return data, mime


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        print(f"[{self.address_string()}] {format % args}")

    def _send(self, status: int, body: bytes, content_type: str):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = unquote(parsed.path)

        if path in ("/", "/index.html"):
            self._send(200, UNREAD_HTML.encode("utf-8"), "text/html; charset=utf-8")
            return

        if path in ("/read", "/read/"):
            self._send(200, READ_HTML.encode("utf-8"), "text/html; charset=utf-8")
            return

        if path == "/api/list":
            qs = parse_qs(parsed.query)
            status = qs.get("status", ["unread"])[0]
            articles = list_wechat_articles(status=status)
            self._send(200, json.dumps(articles, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")
            return

        if path == "/api/article":
            qs = parse_qs(parsed.query)
            slug = qs.get("slug", [""])[0]
            status = qs.get("status", ["unread"])[0]
            rendered = render_wechat_article(slug, status=status)
            if rendered is None:
                self._send(404, b"not found", "text/plain; charset=utf-8")
                return
            self._send(200, rendered.encode("utf-8"), "text/html; charset=utf-8")
            return

        m = re.match(r"^/assets/([^/]+)/(.+)$", path)
        if m:
            data, mime = serve_asset(m.group(1), m.group(2))
            if data:
                self._send(200, data, mime)
                return
            self._send(404, b"not found", "text/plain; charset=utf-8")
            return

        m = re.match(r"^/assets-read/([^/]+)/(.+)$", path)
        if m:
            data, mime = serve_asset(m.group(1), m.group(2), read=True)
            if data:
                self._send(200, data, mime)
                return
            self._send(404, b"not found", "text/plain; charset=utf-8")
            return

        self._send(404, b"not found", "text/plain; charset=utf-8")

    def do_POST(self):
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length) if content_length else b""

        if path == "/api/mark-read":
            try:
                data = json.loads(body)
                slug = data.get("slug", "")
                if mark_article_read(slug):
                    self._send(200, b'{"ok":true}', "application/json")
                else:
                    self._send(404, b'{"error":"not found"}', "application/json")
            except Exception:
                self._send(400, b'{"error":"bad request"}', "application/json")
            return

        if path == "/api/delete":
            try:
                data = json.loads(body)
                slug = data.get("slug", "")
                if delete_article(slug):
                    self._send(200, b'{"ok":true}', "application/json")
                else:
                    self._send(404, b'{"error":"not found"}', "application/json")
            except Exception:
                self._send(400, b'{"error":"bad request"}', "application/json")
            return

        self._send(405, b"method not allowed", "text/plain; charset=utf-8")


class ReusableTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True


def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


def main():
    os.makedirs(WECHAT_DIR, exist_ok=True)
    ip = get_local_ip()
    print(f"文章目录: {WECHAT_DIR}")
    print(f"本机访问: http://127.0.0.1:{PORT}")
    print(f"局域网:   http://{ip}:{PORT}")
    print("Ctrl+C 停止服务")
    with ReusableTCPServer((HOST, PORT), Handler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n已停止")


if __name__ == "__main__":
    main()
