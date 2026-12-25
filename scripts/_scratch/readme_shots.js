// 生成 README 用真实运行截图：统计分析看板 + 医案检索列表
// 用法: NODE_PATH=<含 playwright 的 node_modules> node scripts/_scratch/readme_shots.js
const { chromium } = require('playwright');
const fs = require('fs');

const BASE = process.env.SHOT_BASE || 'http://localhost:5174';
const OUT = 'docs/screenshots';

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1560 }, deviceScaleFactor: 2 });
  await page.goto(`${BASE}/login`);
  await page.waitForTimeout(1200);
  await page.fill('input[placeholder="用户名"]', 'admin');
  await page.fill('input[placeholder="密码"]', 'admin123');
  await page.click('button:has-text("登 录")');
  await page.waitForTimeout(2500);

  await page.goto(`${BASE}/stats`);
  await page.waitForTimeout(4000); // 等图表渲染
  await page.screenshot({ path: `${OUT}/stats-dashboard.png`, fullPage: true });
  console.log('saved stats-dashboard.png');

  await page.setViewportSize({ width: 1600, height: 1000 });
  await page.goto(`${BASE}/cases`);
  await page.waitForTimeout(2500);
  await page.screenshot({ path: `${OUT}/cases-list.png` });
  console.log('saved cases-list.png');
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });