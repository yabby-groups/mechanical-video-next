// Run with the installed ego-browser nodejs -e runtime.
const name = "君哥拆机器 · 运营与选题";
const entry = (await listTaskSpaces()).find(space => space.name === name);
if (entry && entry.ownership !== "agent") throw new Error("Task space is not agent-controlled");
const task = !entry ? await createTaskSpace(name) : await useTaskSpace(entry.id);
const page = entry ? await task.newPage() : task.page("p1");
try {
    await page.goto("https://creator.douyin.com/creator-micro/creator-count/", {timeout: 12000})
        .catch(error => { if (error.name !== "PageNavigationTimeoutError") throw error; });
    await page.waitForSelector('text="抖音实时热点"', {state: "visible", timeout: 7000});
    await page.waitForFunction(
        () => document.querySelectorAll('a[href*="arithmetic-index/hot"]').length > 0,
        undefined, {timeout: 7000},
    );
    const records = await page.evaluate(() => {
        const titles = ["抖音实时热点", "抖音飙升热点"];
        return titles.flatMap(title => {
            const heading = [...document.querySelectorAll("div, span, h2, h3")].find(node =>
                node.children.length === 0 && node.textContent.trim() === title);
            let panel = heading?.parentElement;
            while (panel && !panel.querySelector('a[href*="arithmetic-index/hot"]')) {
                panel = panel.parentElement;
            }
            if (!panel || titles.some(other => other !== title && panel.innerText.includes(other))) {
                return [];
            }
            return [...panel.querySelectorAll('a[href*="arithmetic-index/hot"]')].flatMap((link, i) => {
                const original = link.innerText.trim();
                const cell = link.closest(".byted-table-cell-body");
                const value = cell?.nextElementSibling?.innerText.trim();
                const key = new URL(link.href).searchParams.get("topic_name");
                return original && key ? [{title, original, key, url: link.href, rank: i + 1,
                    index: /^[\d.]+[万亿]?$/.test(value ?? "") ? value : "UNKNOWN"}] : [];
            });
        });
    });
    if (!records.length) throw new Error("Official index had no readable ranking rows");
    const now = new Date();
    const observed = now.toISOString();
    const signals = records.map(({title, original, key, url, rank, index}) => ({
        platform: "douyin",
        type: title === "抖音实时热点" ? "hot_index" : "rising_index",
        key, original, url,
        observed_at: observed,
        expires_at: new Date(now.getTime() + 24 * 60 * 60 * 1000).toISOString(),
        metrics: {rank, index_display: index, search_volume: "UNKNOWN", views: "UNKNOWN"},
        scope: title + "网页首屏。index_display 保留页面显示精度",
        credibility: "official_visible_ui",
    }));
    console.log("DOUYIN_TOPIC_DISCOVERY " +
        JSON.stringify({version: 1, recorded_at: observed, signals, candidates: []}));
} finally {
    await (entry ? page.close() : task.finish({keep: []})).catch(() => {});
}
