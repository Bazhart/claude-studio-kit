# Deploy the map to a shareable link (Vercel)

The map is one self-contained `index.html`, so hosting is trivial. Vercel gives a free
public URL like `your-project.vercel.app`.

## Installs

1. **Node.js** (for the CLI) — https://nodejs.org
2. **Vercel CLI**:
   ```bash
   npm install -g vercel
   ```
3. **A Vercel account** (free) and login:
   ```bash
   vercel login
   ```
   Check you're in: `vercel whoami`

No paid plan needed; the free "Hobby" tier hosts static sites fine.

## Deploy

Put **only** the finished `index.html` in an isolated folder so you never upload the
scraped data or flyer images:

```bash
mkdir -p out/deploy && cp out/index.html out/deploy/index.html
cd out/deploy && vercel deploy --prod --yes
```

First run creates the project (named after the folder). The command prints two URLs —
use the clean **production alias** (`<project>.vercel.app`) to share.

## Verify it's public (important for sharing)

New Vercel projects can sometimes sit behind a login wall. Confirm friends can open it:

```bash
curl -s -o /dev/null -w "%{http_code}\n" https://<project>.vercel.app   # want: 200
curl -s https://<project>.vercel.app | grep -o "<title>[^<]*</title>"    # should show your map title, not a Vercel login page
```

If it returns 401 or shows a Vercel auth page, turn off Deployment Protection for the
project in the Vercel dashboard (Project → Settings → Deployment Protection), then
redeploy.

## Update later

Re-running the build + the same deploy command updates the same URL:

```bash
cp out/index.html out/deploy/index.html && cd out/deploy && vercel deploy --prod --yes
```

## No-account alternative

If the user doesn't want a Vercel account, the `index.html` still works on its own —
they can open it locally or drop it into any static host (GitHub Pages, Netlify drop,
etc.). It needs no server or keys.
