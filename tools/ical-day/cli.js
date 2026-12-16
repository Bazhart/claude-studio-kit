#!/usr/bin/env node
// ical-day CLI: the same parser as the endpoint, for a local .ics file or a URL.
//   node cli.js calendar.ics --from 2027-01-04 --days 3 --tz Europe/Paris
//   node cli.js "$GOOGLE_ICAL_URL" --days 7 --tz America/New_York --pretty
import fs from 'node:fs';
import { eventsFor } from './api/calendar.js';

const args = process.argv.slice(2);
const opt = (name, dflt) => { const i = args.indexOf('--' + name); return i >= 0 ? args[i + 1] : dflt; };
const src = args.find((a, i) => !a.startsWith('--') && !(i > 0 && args[i - 1].startsWith('--')));
if (!src) { console.error('usage: ical-day <file.ics | url> [--from YYYY-MM-DD] [--days N] [--tz Zone] [--pretty]'); process.exit(1); }

const tz = opt('tz', Intl.DateTimeFormat().resolvedOptions().timeZone);
const from = opt('from', new Date().toLocaleDateString('en-CA', { timeZone: tz }));
const days = Math.max(1, Math.min(31, parseInt(opt('days', '1'), 10)));
const text = /^https?:\/\//.test(src) ? await (await fetch(src)).text() : fs.readFileSync(src, 'utf8');
const out = eventsFor(text, from, days, tz);

if (!args.includes('--pretty')) { console.log(JSON.stringify({ days: out }, null, 1)); process.exit(0); }
const hm = (m) => `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
for (const [day, evs] of Object.entries(out)) {
  console.log(`\n${day}`);
  if (!evs.length) console.log('  (nothing)');
  for (const e of evs) console.log(`  ${e.all ? 'all day    ' : hm(e.s) + '–' + hm(e.e)}  ${e.t}${e.l ? '  @ ' + e.l : ''}`);
}
