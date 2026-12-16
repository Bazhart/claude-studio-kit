# ical-day

**Turn a Google Calendar (or any `.ics`) into a clean per-day timeline**: recurring events expanded, moved and cancelled instances respected, all-day events kept, overnight events split at midnight, and times as minutes in *your* time zone.

```json
{"days":{"2027-01-05":[{"s":0,"e":90,"t":"Late session","l":"","all":false},
                       {"s":660,"e":675,"t":"Team standup (moved)","l":"Video call","all":false}]}}
```

Built for dashboards, morning briefs and agents that need to know "what does my day look like?" without a calendar API, OAuth or a database.

## CLI

```bash
npm install
node cli.js examples/sample.ics --from 2027-01-04 --days 3 --tz Europe/Paris --pretty
node cli.js "$GOOGLE_ICAL_URL" --days 7 --pretty      # your calendar's secret iCal address
npm test
```

## Serverless endpoint (Vercel)

`api/calendar.js` is a drop-in Vercel function:

```
POST /api/calendar   {"url": "<Google iCal address>", "from": "YYYY-MM-DD", "days": 1-14, "tz": "Europe/Paris"}
```

- The secret iCal address travels in the **body**, never a query string, so it isn't written to request logs. Nothing is stored.
- Only `https://calendar.google.com/calendar/ical/.../basic.ics` addresses are fetched, so it can't be used to make your server read anything else.
- Set `ICAL_DAY_TOKEN` to require `Authorization: Bearer <token>` on every request.

Find your address in Google Calendar → Settings → your calendar → *Secret address in iCal format*. Treat it like a password.
