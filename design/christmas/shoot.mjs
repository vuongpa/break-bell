import { createRequire } from 'node:module';
import { mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const require = createRequire(process.env.PLAYWRIGHT_FROM);
const { chromium } = require('playwright');
const root = fileURLToPath(new URL('.', import.meta.url));
mkdirSync(`${root}shots`, { recursive: true });

const browser = await chromium.launch({ executablePath: process.env.CHROMIUM });
try {
  const errors = [];
  const font = process.argv[2] ?? 'noel';
  for (const theme of ['card', 'night', 'gift']) {
    for (const name of ['request', 'favourites']) {
      for (const [device, viewport] of [
        ['mobile', { width: 390, height: 844 }],
        ['desktop', { width: 1280, height: 800 }],
      ]) {
        const page = await browser.newPage({ viewport: { width: viewport.width + 200, height: viewport.height + 100 } });
        page.on('console', (message) => message.type() === 'error' && errors.push(message.text()));
        page.on('pageerror', (error) => errors.push(error.message));
        await page.goto(`file://${root}index.html#theme=${theme}&font=${font}&page=${name}&device=${device}`);
        await page.addStyleTag({ content: `body{display:block} nav{display:none} #view{width:${viewport.width}px!important;height:${viewport.height}px!important;max-height:none!important;border:0!important;border-radius:0!important;box-shadow:none!important} main{display:block}` });
        await page.waitForTimeout(900);
        await page.locator('#view').screenshot({ path: `${root}shots/${theme}-${name}-${device}.png`.replace('.png', `-${font}.png`) });
        if (device === 'mobile') {
          const frame = page.frames()[1];
          const height = await frame.evaluate(() => document.documentElement.scrollHeight);
          await page.setViewportSize({ width: 600, height: height + 40 });
          await page.addStyleTag({ content: `#view{height:${height}px!important}` });
          await page.waitForTimeout(400);
          await page.locator('#view').screenshot({ path: `${root}shots/${theme}-${name}-full-${font}.png` });
          if (name === 'request') {
            await frame.fill('[data-testid=request-link]', 'https://youtu.be/dQw4w9WgXcQ');
            await frame.fill('[data-testid=request-name]', 'Vương');
            await frame.click('[data-testid=request-send]');
            await page.waitForTimeout(600);
            console.log(theme, await frame.textContent('[data-testid=request-result]'));
          }
        }
        await page.close();
      }
    }
  }
  console.log('errors', errors);
} finally {
  await browser.close();
}
