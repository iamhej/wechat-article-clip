import { execSync } from "child_process";
import { chromium } from "playwright";
import { JSDOM } from "jsdom";
import { Readability } from "@mozilla/readability";
import TurndownService from "turndown";
import { existsSync, mkdirSync } from "fs";
import { join } from "path";

const SAVE_DIR = "./wechat-articles";
const POLL_INTERVAL = 2000;

if (!existsSync(SAVE_DIR)) mkdirSync(SAVE_DIR, { recursive: true });

const turndown = new TurndownService({
  headingStyle: "atx",
  codeBlockStyle: "fenced",
});

let lastClip = "";
let processing = false;

function getClipboard(): string {
  try {
    return execSync("pbpaste", { encoding: "utf-8" }).trim();
  } catch {
    return "";
  }
}

function sanitizeFilename(name: string): string {
  return name.replace(/[\/\\:*?"<>|]/g, "_").slice(0, 100);
}

async function downloadImage(
  imgUrl: string,
  imgDir: string,
  index: number
): Promise<string | null> {
  try {
    const res = await fetch(imgUrl, {
      headers: {
        Referer: "https://mp.weixin.qq.com/",
        "User-Agent":
          "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
      },
    });
    if (!res.ok) return null;

    const contentType = res.headers.get("content-type") || "";
    let ext = "png";
    if (contentType.includes("jpeg") || contentType.includes("jpg")) ext = "jpg";
    else if (contentType.includes("gif")) ext = "gif";
    else if (contentType.includes("webp")) ext = "webp";
    else if (contentType.includes("svg")) ext = "svg";

    const filename = `img_${String(index).padStart(2, "0")}.${ext}`;
    const filepath = join(imgDir, filename);
    const buffer = await res.arrayBuffer();
    await Bun.write(filepath, buffer);
    return filename;
  } catch (e) {
    console.log(`  ⚠️ 图片下载失败: ${e}`);
    return null;
  }
}

async function fetchAndSave(url: string) {
  if (processing) return;
  processing = true;
  console.log(`🔗 检测到公众号链接: ${url}`);

  let browser;
  try {
    browser = await chromium.launch({ headless: true });
    const context = await browser.newContext({
      userAgent:
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    });
    const page = await context.newPage();
    await page.goto(url, { waitUntil: "networkidle", timeout: 30000 });

    await page.waitForSelector("#js_content", { timeout: 10000 }).catch(() => {});

    await page.evaluate(async () => {
      const delay = (ms: number) => new Promise((r) => setTimeout(r, ms));
      for (let i = 0; i < document.body.scrollHeight; i += 500) {
        window.scrollTo(0, i);
        await delay(100);
      }
      window.scrollTo(0, 0);
      await delay(500);
    });

    await page.evaluate(() => {
      document.querySelectorAll("img[data-src]").forEach((img) => {
        const dataSrc = img.getAttribute("data-src");
        if (dataSrc) img.setAttribute("src", dataSrc);
      });
    });

    const meta = await page.evaluate(() => {
      const accountEl = document.querySelector("#js_name") ||
        document.querySelector(".rich_media_meta_nickname");
      const account = accountEl?.textContent?.trim() || "";

      const dateEl = document.querySelector("#publish_time") ||
        document.querySelector(".rich_media_meta_date");
      const publishDate = dateEl?.textContent?.trim() || "";

      const author = document.querySelector('meta[name="author"]')?.getAttribute("content") || "";

      return { account, publishDate, author };
    });

    const html = await page.content();
    await browser.close();
    browser = undefined;

    const dom = new JSDOM(html, { url });
    const reader = new Readability(dom.window.document);
    const article = reader.parse();

    if (!article) {
      console.log("❌ 无法解析文章内容");
      processing = false;
      return;
    }

    const title = article.title || "untitled";
    const date = new Date().toISOString().slice(0, 10);
    const slug = sanitizeFilename(title);
    const articleDir = `${date}-${slug}`;
    const imgDirName = "assets";
    const fullArticleDir = join(SAVE_DIR, articleDir);
    const fullImgDir = join(fullArticleDir, imgDirName);

    mkdirSync(fullImgDir, { recursive: true });

    const contentDom = new JSDOM(article.content);
    const images = contentDom.window.document.querySelectorAll("img");
    const imgMap = new Map<string, string>();
    let imgIndex = 0;

    console.log(`📷 发现 ${images.length} 张图片，正在下载...`);

    for (const img of images) {
      const src = img.getAttribute("src") || img.getAttribute("data-src");
      if (!src || src.startsWith("data:")) continue;

      const absoluteSrc = src.startsWith("http")
        ? src
        : new URL(src, url).href;

      if (imgMap.has(absoluteSrc)) {
        img.setAttribute("src", imgMap.get(absoluteSrc)!);
        continue;
      }

      const localName = await downloadImage(absoluteSrc, fullImgDir, imgIndex++);
      if (localName) {
        const localPath = `${imgDirName}/${localName}`;
        imgMap.set(absoluteSrc, localPath);
        img.setAttribute("src", localPath);
        console.log(`  ✅ ${localName}`);
      }
    }

    const updatedHtml = contentDom.window.document.body.innerHTML;
    const markdown = turndown.turndown(updatedHtml);

    const filepath = join(fullArticleDir, `${slug}.md`);
    const accountLine = meta.account ? `> 公众号: ${meta.account}` : "";
    const authorLine = meta.author && meta.author !== meta.account ? `> 作者: ${meta.author}` : "";
    const pubDateLine = meta.publishDate ? `> 发布时间: ${meta.publishDate}` : "";
    const metaLines = [accountLine, authorLine, pubDateLine, `> 来源: ${url}`, `> 保存时间: ${new Date().toISOString()}`]
      .filter(Boolean)
      .join("\n");
    const output = `# ${title}\n\n${metaLines}\n\n${markdown}\n`;

    await Bun.write(filepath, output);
    console.log(`✅ 已保存: ${filepath} (${imgIndex} 张图片)`);

    try {
      const safeTitle = title.replace(/["""'\\]/g, " ");
      execSync(
        `osascript -e 'display notification "${safeTitle}" with title "公众号文章已保存"'`
      );
    } catch {}
  } catch (e) {
    console.log(`❌ 抓取失败: ${e}`);
    if (browser) await browser.close().catch(() => {});
  } finally {
    processing = false;
  }
}

console.log("📋 剪贴板监听已启动，等待公众号链接...");
console.log(`📁 文章保存目录: ${SAVE_DIR}`);

lastClip = getClipboard();

setInterval(() => {
  const clip = getClipboard();
  if (clip && clip !== lastClip) {
    lastClip = clip;
    const urlMatch = clip.match(
      /https?:\/\/mp\.weixin\.qq\.com\/s[^\s)}\]"']*/
    );
    if (urlMatch) {
      fetchAndSave(urlMatch[0]);
    }
  }
}, POLL_INTERVAL);
