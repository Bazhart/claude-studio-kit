# Setup — installs & first run

This skill drives a real Chrome window logged into Instagram and scrapes with Node.
Everything you need to install, in order.

## Installs

1. **Google Chrome** — the desktop browser. https://www.google.com/chrome/
2. **Node.js 18+** — https://nodejs.org (18+ ships a global `fetch`, which the scraper uses).
   Verify: `node --version`
3. **The Chrome DevTools Protocol client** (one npm package):
   ```bash
   npm install chrome-remote-interface
   ```
   Run the skill's scripts from a folder where this resolves. (Alternative: `npm i -g
   chrome-remote-interface` and `export NODE_PATH=$(npm root -g)`.)
4. **Claude Code** — you're already here if you're reading this.

No API keys, no Instagram developer account, no paid services. You log into Instagram
normally in a browser window.

## Launch Chrome with remote debugging + log in

Chrome 136+ only allows remote debugging on a **dedicated** profile (its own
`--user-data-dir`). Launch one just for this:

```bash
# macOS
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  --remote-debugging-port=9222 --user-data-dir="$HOME/.ig-saves-profile" \
  --no-first-run --no-default-browser-check about:blank &

# Linux
google-chrome --remote-debugging-port=9222 --user-data-dir="$HOME/.ig-saves-profile" about:blank &

# Windows (PowerShell)
& "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="$env:USERPROFILE\.ig-saves-profile" about:blank
```

In that new window, **log into Instagram** (you type your own password — the skill
never sees it). The session stays in that profile, so next time you just relaunch the
same command.

Check it's live:
```bash
curl -s http://127.0.0.1:9222/json/version
```

## Troubleshooting

- **Port 9222 busy / can't connect** — quit other Chrome instances using that profile, relaunch.
- **"Could not detect username"** — you're not logged in in that profile; log in and rerun.
- **Rate limited ("please wait a few minutes")** — Instagram throttles fast scraping. Wait, then rerun with a smaller `--max`.
- **Slow connection** — carousels load lazily; the scraper waits ~7s per post. Increase the waits in `scripts/scrape-collection.js` if slides come back empty.
