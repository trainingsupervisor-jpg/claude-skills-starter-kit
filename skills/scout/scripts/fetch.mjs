// fetch.mjs — Playwright render-fetch for the /scout skill ("Browser Service").
// Renders JS-heavy / infinite-scroll / bot-gated pages that WebFetch can't read,
// then dumps clean text (or HTML / links) to stdout for the scout to score.
//
// Usage:
//   node fetch.mjs <url> [--links] [--html] [--wait=ms] [--scroll=N] [--max=chars]
//
//   --links      also print a deduped list of <a href> links (href | text)
//   --html       print rendered HTML instead of innerText
//   --wait=ms    extra wait after load for client rendering (default 1500)
//   --scroll=N   scroll down N times to trigger lazy-load / infinite scroll (default 0)
//   --max=chars  cap text/html output length (default 6000)
//
// Exit codes: 0 ok · 1 fetch error · 2 bad usage
import { chromium } from 'playwright';

const args = process.argv.slice(2);
const url = args.find((a) => !a.startsWith('--'));
const flag = (name, def) => {
  const a = args.find((x) => x.startsWith('--' + name + '='));
  return a ? a.split('=')[1] : def;
};
if (!url) {
  console.error('Usage: node fetch.mjs <url> [--links] [--html] [--wait=ms] [--scroll=N] [--max=chars]');
  process.exit(2);
}
const wantLinks = args.includes('--links');
const wantHtml = args.includes('--html');
const waitMs = Number(flag('wait', '1500'));
const scrollN = Number(flag('scroll', '0'));
const maxChars = Number(flag('max', '6000'));

const browser = await chromium.launch({ headless: true });
const context = await browser.newContext({
  userAgent:
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36',
  viewport: { width: 1366, height: 900 },
  locale: 'en-US',
});
const page = await context.newPage();
let code = 0;
try {
  const resp = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 });
  await page.waitForTimeout(waitMs);
  for (let i = 0; i < scrollN; i++) {
    await page.mouse.wheel(0, 5000);
    await page.waitForTimeout(900);
  }
  const title = await page.title();
  console.log('### URL: ' + url);
  console.log('### HTTP: ' + (resp ? resp.status() : 'n/a'));
  console.log('### TITLE: ' + title);
  if (wantHtml) {
    const html = await page.content();
    console.log('### HTML (' + html.length + ' chars, showing ' + Math.min(html.length, maxChars) + '):');
    console.log(html.slice(0, maxChars));
  } else {
    const text = await page.evaluate(() => (document.body ? document.body.innerText : ''));
    console.log('### TEXT (' + text.length + ' chars, showing ' + Math.min(text.length, maxChars) + '):');
    console.log(text.slice(0, maxChars));
  }
  if (wantLinks) {
    const links = await page.evaluate(() =>
      Array.from(document.querySelectorAll('a[href]')).map((a) => ({
        href: a.href,
        text: (a.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 80),
      })),
    );
    const seen = new Set();
    const out = [];
    for (const l of links) {
      if (l.href && !seen.has(l.href)) {
        seen.add(l.href);
        out.push(l.href + ' | ' + l.text);
      }
    }
    console.log('### LINKS (' + out.length + ', showing up to 250):');
    console.log(out.slice(0, 250).join('\n'));
  }
} catch (e) {
  console.error('### ERROR: ' + e.message);
  code = 1;
} finally {
  await browser.close();
}
process.exit(code);
