import { createRequire } from 'node:module';
import { mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const require = createRequire(process.env.PLAYWRIGHT_FROM);
const { chromium } = require('playwright');
const root = fileURLToPath(new URL('.', import.meta.url));
mkdirSync(`${root}shots`, { recursive: true });

const themes = (process.argv[2] ?? 'mai,dao,lixi').split(',');
const fonts = { mai: 'keotet', dao: 'thuphap', lixi: 'photet' };
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || undefined });
try {
  const errors = [];
  for (const theme of themes) {
    for (const [name, device, viewport] of [
      ['request', 'desktop', { width: 1280, height: 800 }],
      ['request', 'mobile', { width: 390, height: 844 }],
      ['favourites', 'desktop', { width: 1280, height: 800 }],
    ]) {
      const page = await browser.newPage({ viewport: { width: viewport.width + 200, height: viewport.height + 100 } });
      page.on('console', (message) => message.type() === 'error' && errors.push(message.text()));
      page.on('pageerror', (error) => errors.push(error.message));
      await page.goto(`file://${root}index.html#theme=${theme}&font=${process.argv[3] ?? fonts[theme]}&page=${name}&device=${device}`);
      await page.addStyleTag({ content: `body{display:block} nav{display:none} #view{width:${viewport.width}px!important;height:${viewport.height}px!important;max-height:none!important;border:0!important;border-radius:0!important;box-shadow:none!important} main{display:block}` });
      await page.waitForTimeout(1500);
      await page.locator('#view').screenshot({ path: `${root}shots/${theme}-${name}-${device}.png` });
      if (name === 'request') {
        const frame = page.frames()[1];
        const height = await frame.evaluate(() => document.documentElement.scrollHeight);
        await page.setViewportSize({ width: viewport.width + 200, height: height + 40 });
        await page.addStyleTag({ content: `#view{height:${height}px!important}` });
        await page.waitForTimeout(600);
        await page.locator('#view').screenshot({ path: `${root}shots/${theme}-${device}-full.png` });
      }
      await page.close();
    }
  }
  console.log('errors', errors);
} finally {
  await browser.close();
}
