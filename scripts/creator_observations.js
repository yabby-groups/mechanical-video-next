// Read-only creator-center exports. Executed by ego-browser nodejs -e.
// OUTPUT_DIR is replaced by operations_archive.collect_current with a private path.
const fs = await import("node:fs/promises");
const outputDir = OUTPUT_DIR;
const taskName = "君哥拆机器 · 运营与选题";
const entry = (await listTaskSpaces()).find((space) => space.name === taskName);
const task = !entry
  ? await createTaskSpace(taskName)
  : entry.ownership === "agent" ? await useTaskSpace(entry.id) : null;
if (!task) {
  console.log("CREATOR_CAPTURE " + JSON.stringify({status: "USER_CONTROL"}));
} else {
  const pages = await task.pages();
  const byLabel = new Map(pages.map((page) => [page.label, page]));
  const p1 = byLabel.get("p1") || task.page("p1");
  const p2 = byLabel.get("p2") || await task.newPage();
  const p3 = byLabel.get("p3") || await task.newPage();
  const result = {status: "OBSERVED", platforms: {douyin: [], xiaohongshu: [], wechat_channels: []}};
  await fs.mkdir(outputDir, {recursive: true, mode: 0o700});
  async function exportButtons(page) {
    await page.waitForFunction(() => [...document.querySelectorAll("button")].some(
      b => b.innerText.trim() === "导出数据" && !b.disabled), undefined, {timeout: 18000}).catch(() => false);
    const count = await page.evaluate(() => [...document.querySelectorAll("button")]
      .filter(b => b.innerText.trim() === "导出数据").length);
    const button = 'loc=role:button[name="导出数据"]';
    return count === 1 ? [button] : Array.from({length: count}, (_, i) => "text=导出数据 >> nth=" + i);
  }
  async function navigate(page, url, expectedText) {
    try {
      await page.goto(url, {timeout: 12000});
    } catch {}
    await page.waitForFunction((text) => document.body.innerText.includes(text), expectedText,
      {timeout: 14000}).catch(() => false);
    return page.evaluate(() => document.body.innerText);
  }
  async function saveExport(page, target, filename, platform, label) {
    try {
      const downloadWait = page.waitForEvent("download", {timeout: 14000}).catch(() => null);
      await page.click(target);
      const download = await downloadWait;
      if (!download) {
        result.platforms[platform].push({label, status: "NO_DOWNLOAD"});
        return false;
      }
      await download.saveAs(outputDir + "/" + filename);
      result.platforms[platform].push({label, status: "OBSERVED", filename});
      return true;
    } catch (error) {
      result.platforms[platform].push({label, status: "UNAVAILABLE", reason: error.name || "BrowserError"});
      return false;
    }
  }
  async function latestTraffic(detail, id) {
    await detail.click("text=流量分析");
    await detail.waitForFunction(() => {
      const text = document.body.innerText;
      return text.includes("内容吸引力") && text.includes("平均播放占比") &&
        /(?:推荐页|朋友页|个人主页|搜索|关注页|其他)\s+[\d.]+%/.test(text.split("流量来源").pop());
    }, undefined, {timeout: 9000}).catch(() => false);
    const {text, index} = await detail.evaluate((work) => {
      if (!location.pathname.endsWith("/" + work)) throw Error("Unexpected work");
      const text = document.body.innerText.split("搜索关键词")[0];
      const buttons = [...document.querySelectorAll("button")].filter(b => b.innerText.trim() === "导出");
      const index = buttons.findIndex(b => !b.disabled &&
        b.parentElement?.parentElement?.parentElement?.innerText.trim().startsWith("内容吸引力"));
      return {text, index};
    }, id);
    if (!text.includes("内容吸引力")) throw Error("Traffic unavailable");
    await fs.writeFile(outputDir + "/dy-" + id + "-traffic-settled.txt", text, {mode: 0o600, flag: "wx"});
    if (index >= 0) {
      await saveExport(detail, "text=导出 >> nth=" + index, "dy-" + id + "-retention.xlsx", "douyin", "retention");
    } else {
      result.platforms.douyin.push({label: "retention", status: "EXPORT_BUTTON_UNAVAILABLE"});
    }
  }
  async function latestComments(page) {
    const index = await page.evaluate(() => {
      const all = [...document.querySelectorAll("[data-comment-entry-guide-target]")];
      const pinned = document.body.innerText.split("\n").filter(t => t === "置顶").length;
      return pinned < all.length ? pinned : -1;
    });
    if (index < 0) return;
    const popup = page.waitForEvent("popup", {timeout: 8000}).catch(() => null);
    await page.click("[data-comment-entry-guide-target] >> nth=" + index);
    const detail = await popup;
    if (!detail) return;
    try {
      await detail.waitForFunction(() => /共\s*\d+\s*条评论/.test(document.body.innerText),
        undefined, {timeout: 12500}).catch(() => false);
      const data = await detail.evaluate(() => ({
        id: location.pathname.split("/").pop(),
        observed: new Date().toISOString(),
        count: document.body.innerText.match(/共\s*(\d+)\s*条评论/)?.[1] || null,
        comments: [...document.querySelectorAll("[class^=comment-main]")].map(el => ({
          time: el.querySelector("[class^=time-]")?.innerText,
          text: [...(el.querySelector("[class^=text-]")?.childNodes || [])]
            .map(node => node.alt || node.textContent).join("")
        }))
      }));
      if (!/^\d+$/.test(data.id)) return;
      const prefix = outputDir + "/dy-" + data.id;
      if (data.count !== null || data.comments.length) {
        await fs.writeFile(prefix + "-comments.json", JSON.stringify(data), {mode: 0o600, flag: "wx"});
        result.platforms.douyin.push({label: "comments", status: "OBSERVED", visible: data.comments.length});
      } else {
        result.platforms.douyin.push({label: "comments", status: "UNAVAILABLE"});
      }
      if ((await detail.snapshot()).includes("总览")) {
        await detail.click("text=总览");
        await detail.waitForFunction(() => document.body.innerText.includes("跳出率"),
          undefined, {timeout: 8000}).catch(() => false);
        const overview = await detail.evaluate(() => document.body.innerText.split("有爱评论")[0]);
        await fs.writeFile(prefix + "-overview.txt", overview, {mode: 0o600, flag: "wx"});
      }
      await latestTraffic(detail, data.id).catch(() =>
        result.platforms.douyin.push({label: "retention", status: "UNAVAILABLE"}));
    } finally {
      await detail.close().catch(() => {});
    }
  }
  async function douyin() {
    const dyText = await navigate(p1, "https://creator.douyin.com/creator-micro/content/manage", "导出数据");
    if (!dyText.includes("内容管理")) {
      result.platforms.douyin.push({label: "works", status: "LOGIN_REQUIRED"});
    } else {
      const buttons = await exportButtons(p1);
      if (buttons.length) await saveExport(p1, buttons[0], "douyin-works.xlsx", "douyin", "works");
      else result.platforms.douyin.push({label: "works", status: "EXPORT_BUTTON_UNAVAILABLE"});
      await latestComments(p1).catch(() => result.platforms.douyin.push({label: "comments", status: "UNAVAILABLE"}));
      const center = await navigate(p1, "https://creator.douyin.com/creator-micro/data-center/operation", "粉丝数据");
      if (center.includes("作品数据")) {
        const buttons = await exportButtons(p1);
        if (buttons[0]) await saveExport(p1, buttons[0], "douyin-account-0.xlsx", "douyin", "work_daily");
        else result.platforms.douyin.push({label: "work_daily", status: "EXPORT_BUTTON_UNAVAILABLE"});
        const updated = await exportButtons(p1);
        if (updated[1]) await saveExport(p1, updated[1], "douyin-account-1.xlsx", "douyin", "fans_daily");
        else result.platforms.douyin.push({label: "fans_daily", status: "EXPORT_BUTTON_UNAVAILABLE"});
      } else {
        result.platforms.douyin.push({label: "account", status: "UNAVAILABLE"});
      }
    }
  }
  async function xiaohongshu() {
    const xhsText = await navigate(p2, "https://creator.xiaohongshu.com/statistics/data-analysis", "笔记数据");
    if (!xhsText.includes("笔记数据")) {
      result.platforms.xiaohongshu.push({label: "works", status: "LOGIN_REQUIRED"});
    } else {
      const buttons = await exportButtons(p2);
      if (buttons[0]) await saveExport(p2, buttons[0], "xiaohongshu-works.xlsx", "xiaohongshu", "works");
      else result.platforms.xiaohongshu.push({label: "works", status: "EXPORT_BUTTON_UNAVAILABLE"});
      const account = await navigate(p2, "https://creator.xiaohongshu.com/statistics/account/v2", "涨粉数据");
      if (account.includes("观看数据") && account.includes("涨粉数据")) {
        await saveExport(p2, "text=导出数据", "xhs-views.xlsx", "xiaohongshu", "views");
        await p2.click("text=涨粉数据");
        await p2.waitForFunction(() => /新增关注|新增粉丝|净涨粉/.test(document.body.innerText),
          undefined, {timeout: 9000});
        await saveExport(p2, "text=导出数据", "xhs-followers.xlsx", "xiaohongshu", "fans");
      }
    }
  }
  async function wechat_channels() {
    await navigate(p3, "https://channels.weixin.qq.com/platform/statistic/post", "视频号助手");
    const wxUrl = await p3.url();
    const wxText = await p3.evaluate(() => document.body.innerText);
    if (wxUrl.includes("/login") || wxText.includes("登录视频号助手")) {
      result.platforms.wechat_channels.push({label: "account_and_works", status: "LOGIN_REQUIRED"});
    } else if (wxText.includes("视频数据") && /导出数据|下载数据/.test(wxText)) {
      await saveExport(p3, wxText.includes("导出数据") ? "text=导出数据" : "text=下载数据",
        "wechat-channels-works.xlsx", "wechat_channels", "works");
    } else {
      result.platforms.wechat_channels.push({label: "account_and_works", status: "UNAVAILABLE"});
    }
  }
  const clients = {douyin, xiaohongshu, wechat_channels};
  // Download events are routed through the shared browser. Keep a single export in flight.
  for (const [platform, collect] of Object.entries(clients)) {
    try { await collect(); }
    catch (error) { result.platforms[platform].push({label: "account", status: error.name || "BrowserError"}); }
  }
  if (!entry) await task.finish({keep: []}).catch(() => {});
  console.log("CREATOR_CAPTURE " + JSON.stringify(result));
}
