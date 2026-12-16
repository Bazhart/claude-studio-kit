#!/usr/bin/env node
// List the logged-in user's Instagram saved collections (name + URL path + id).
// Requires Chrome running with --remote-debugging-port=9222 and an IG session.
import CDP from 'chrome-remote-interface';
const wait = ms => new Promise(r => setTimeout(r, ms));
const evalJS = (R, e) => R.evaluate({ expression: e, returnByValue: true }).then(r => r.result.value);

(async () => {
  const port = 9222;
  const targets = await CDP.List({ port });
  let target = targets.find(t => t.type === 'page' && t.url.includes('instagram.com'))
    || await CDP.New({ port, url: 'https://www.instagram.com/' });
  const client = await CDP({ port, target: target.id });
  const { Page, Runtime } = client;
  await Page.enable(); await Runtime.enable();

  await Page.navigate({ url: 'https://www.instagram.com/' });
  await wait(5000);

  const username = await evalJS(Runtime, `
    (() => {
      for (const img of document.querySelectorAll('img')) {
        if (/profile photo|profile picture/i.test(img.getAttribute('alt') || '')) {
          const a = img.closest('a'), h = a && a.getAttribute('href');
          if (h && /^\\/[^/]+\\/$/.test(h)) return h.replace(/\\//g, '');
        }
      }
      const html = document.documentElement.innerHTML;
      let m = html.match(/"viewer"\\s*:\\s*\\{[^}]*"username"\\s*:\\s*"([^"]+)"/);
      if (m) return m[1];
      m = html.match(/"username"\\s*:\\s*"([^"]+)"/);
      return m ? m[1] : null;
    })()`);
  console.log('USERNAME:', username);
  if (!username) { console.log('Could not detect username — are you logged into Instagram in this Chrome profile?'); await client.close(); return; }

  await Page.navigate({ url: `https://www.instagram.com/${username}/saved/` });
  await wait(5000);
  await evalJS(Runtime, 'window.scrollBy(0,600)'); await wait(1500);

  const cols = await evalJS(Runtime, `
    (() => {
      const out = [], seen = new Set();
      for (const a of document.querySelectorAll('a[href*="/saved/"]')) {
        const href = a.getAttribute('href');
        if (!href || seen.has(href)) continue;
        seen.add(href);
        out.push({ href, name: (a.textContent || '').trim().slice(0, 60) });
      }
      return out;
    })()`);
  console.log('COLLECTIONS:');
  console.log(JSON.stringify(cols, null, 2));
  await client.close();
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
