#!/usr/bin/env node
// Scrape an Instagram saved collection (or profile/any grid of posts).
// For each post: caption + date + type, and download EVERY carousel slide at full
// resolution (the flyers — where addresses/line-ups are printed).
//
// Usage:
//   node scrape-collection.js --path "/<user>/saved/<name>/<id>/" --out trips --max 60
// Output:
//   ./out/<slug>.json                          (one record per post)
//   ./out/<slug>-images/<postIdx>/sNN.jpg      (carousel slides)
import CDP from 'chrome-remote-interface';
import { writeFileSync, mkdirSync, existsSync } from 'fs';
import { join } from 'path';

const args = Object.fromEntries(process.argv.slice(2).reduce((a, v, i, arr) =>
  (v.startsWith('--') ? [...a, [v.slice(2), arr[i + 1]]] : a), []));
const COLLECTION_PATH = args.path;
const SLUG = args.out || 'collection';
const MAX_POSTS = parseInt(args.max || '40', 10);
const MAX_SLIDES = parseInt(args.slides || '12', 10);
if (!COLLECTION_PATH) { console.error('--path "/user/saved/name/id/" is required'); process.exit(1); }

const outDir = join(process.cwd(), 'out');
const imgRoot = join(outDir, `${SLUG}-images`);
mkdirSync(imgRoot, { recursive: true });
const wait = ms => new Promise(r => setTimeout(r, ms));
const evalJS = (R, e) => R.evaluate({ expression: e, returnByValue: true }).then(r => r.result.value);

function parseMeta(ogDesc = '', ogTitle = '') {
  const r = { author: '', caption: '' };
  const m = ogDesc.match(/^[\d.,]+\s+likes?,\s+[\d.,]+\s+comments?\s+-\s+([\w.]+)\s+on\b/i);
  if (m) r.author = m[1];
  const cap = ogDesc.match(/:\s*"([\s\S]*)"\s*\.?\s*$/) || ogTitle.match(/:\s*"([\s\S]*)"\s*$/);
  if (cap) r.caption = cap[1].trim();
  if (!r.author) { const a = ogTitle.match(/^(.*?)\s+on Instagram/i); if (a) r.author = a[1].trim(); }
  return r;
}

async function getClient() {
  const port = 9222;
  const ts = await CDP.List({ port });
  let t = ts.find(x => x.type === 'page' && x.url.includes('instagram.com')) || await CDP.New({ port, url: 'https://www.instagram.com/' });
  const c = await CDP({ port, target: t.id });
  await c.Page.enable(); await c.Runtime.enable();
  await c.Emulation.setDeviceMetricsOverride({ width: 1280, height: 1300, deviceScaleFactor: 1, mobile: false });
  return c;
}

// active carousel slide = content image with the largest VISIBLE area; pick its
// highest-resolution srcset url so flyer text is crisp.
const getMain = (R) => evalJS(R, `(() => {
  const vw = innerWidth, vh = innerHeight;
  const c = [...document.querySelectorAll('img')]
    .filter(i => /t51\\.82787-15|cdninstagram/.test(i.src) && i.naturalWidth > 600)
    .map(i => { const r = i.getBoundingClientRect();
      const vW = Math.max(0, Math.min(r.right, vw) - Math.max(r.left, 0));
      const vH = Math.max(0, Math.min(r.bottom, vh) - Math.max(r.top, 0));
      let best = i.src, bw = 0;
      (i.srcset || '').split(',').forEach(p => { const a = p.trim().split(' '); const n = parseInt(a[1]); if (n > bw) { bw = n; best = a[0]; } });
      return { src: best, vis: vW * vH, w: r.width }; })
    .filter(o => o.w > 380).sort((a, b) => b.vis - a.vis);
  return c[0] || null;
})()`);
const clickNext = (R) => evalJS(R, `(() => { const b = document.querySelector('button[aria-label="Next"]'); if (b) { b.click(); return true; } return false; })()`);

async function collectLinks(R) {
  const count = () => evalJS(R, `document.querySelectorAll('a[href*="/p/"],a[href*="/reel/"]').length`);
  let prev = -1, stable = 0;
  for (let i = 0; i < 30 && stable < 3; i++) {
    await evalJS(R, 'window.scrollBy(0,1600)'); await wait(1400);
    const n = await count();
    if (n >= MAX_POSTS) break;
    if (n === prev) stable++; else { stable = 0; prev = n; }
  }
  return evalJS(R, `[...document.querySelectorAll('a[href*="/p/"],a[href*="/reel/"]')]
    .map(a => a.getAttribute('href')).filter((h,i,a)=>h&&a.indexOf(h)===i)
    .map(h => h.replace(/^\\/[^/]+\\/(p|reel)\\//, '/$1/')).slice(0, ${MAX_POSTS})`);
}

async function scrapePost(c, href, idx) {
  await c.Page.navigate({ url: 'https://www.instagram.com' + href });
  await wait(7000);
  const meta = await evalJS(c.Runtime, `(() => {
    const m = p => (document.querySelector('meta[property="' + p + '"]') || {}).content || '';
    const t = document.querySelector('time[datetime]');
    return { ogDesc: m('og:description'), ogTitle: m('og:title'),
             hasVideo: !!document.querySelector('video'),
             date: t ? t.getAttribute('datetime').slice(0, 10) : '' };
  })()`);
  const { author, caption } = parseMeta(meta.ogDesc, meta.ogTitle);

  const dir = join(imgRoot, String(idx).padStart(2, '0'));
  mkdirSync(dir, { recursive: true });
  const seen = new Set(); let n = 0, misses = 0;
  for (let i = 0; i < MAX_SLIDES + 6 && n < MAX_SLIDES; i++) {
    let m = await getMain(c.Runtime);
    if (!m) { await wait(1500); m = await getMain(c.Runtime); }
    if (m && m.src && !seen.has(m.src)) {
      seen.add(m.src); n++; misses = 0;
      try { const resp = await fetch(m.src); writeFileSync(join(dir, `s${String(n).padStart(2, '0')}.jpg`), Buffer.from(await resp.arrayBuffer())); }
      catch (e) { /* skip */ }
    } else if (++misses >= 3) break;
    const ok = await clickNext(c.Runtime);
    if (!ok && n > 0) break;
    await wait(1600);
  }
  return { idx, href, url: 'https://www.instagram.com' + href, author, caption,
           date: meta.date, type: href.includes('/reel/') || meta.hasVideo ? 'reel' : 'image', slides: n };
}

(async () => {
  const c = await getClient();
  console.log(`Collection: ${COLLECTION_PATH}`);
  await c.Page.navigate({ url: 'https://www.instagram.com' + COLLECTION_PATH }); await wait(4500);
  const hrefs = await collectLinks(c.Runtime);
  console.log(`Found ${hrefs.length} posts`);
  const posts = [];
  for (let i = 0; i < hrefs.length; i++) {
    try {
      const p = await scrapePost(c, hrefs[i], i + 1);
      posts.push(p);
      console.log(`  [${i + 1}/${hrefs.length}] @${p.author || '?'} ${p.slides} slides — ${(p.caption || '').slice(0, 50).replace(/\n/g, ' ')}`);
    } catch (e) { console.log(`  [${i + 1}/${hrefs.length}] FAILED ${hrefs[i]} (${e.message})`); }
  }
  writeFileSync(join(outDir, `${SLUG}.json`), JSON.stringify({ collection: COLLECTION_PATH, scrapedAt: new Date().toISOString(), count: posts.length, posts }, null, 2));
  console.log(`\nSaved out/${SLUG}.json and slides in out/${SLUG}-images/. Now READ those images with vision to extract name/address/time/line-up.`);
  await c.close();
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
