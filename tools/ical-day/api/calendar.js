/* ical-day: turn a Google Calendar into a clean, per-day timeline.

   POST /api/calendar   {url, from:"YYYY-MM-DD", days:1..14, tz:"Europe/Paris"}
   →    {days:{"YYYY-MM-DD":[{s,e,t,l,all}]}}      s/e = minutes after local midnight

   Optional: set ICAL_DAY_TOKEN and every request must send `Authorization: Bearer <token>`.

   The client keeps the calendar's secret iCal address and sends it here in the
   body — never in a query string, so it isn't written to request logs — and
   nothing is stored: the feed is fetched, cut to the days asked for, and
   forgotten. Only Google Calendar feeds are fetched, so this can't be used to
   make the server read anything else. Repeating events are expanded, moved
   and cancelled instances respected, and times are given in the phone's zone. */
import ICAL from 'ical.js';

const ALLOWED = /^https:\/\/calendar\.google\.com\/calendar\/ical\/[^/]+\/(private-[0-9a-f]+|public)\/basic\.ics$/;
const MAX_BYTES = 5e6, MAX_REPEATS = 5000;

export default async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');
  if (req.method !== 'POST') return res.status(405).json({ error: 'POST only' });
  const need = process.env.ICAL_DAY_TOKEN;
  if (need && String(req.headers?.authorization || '') !== 'Bearer ' + need) return res.status(401).json({ error: 'unauthorized' });
  const b = typeof req.body === 'string' ? safeJSON(req.body) : (req.body || {});
  const url = String(b.url || '').trim(), tz = String(b.tz || 'UTC');
  const from = /^\d{4}-\d{2}-\d{2}$/.test(b.from || '') ? b.from : null;
  const days = Math.max(1, Math.min(14, parseInt(b.days, 10) || 1));
  if (!ALLOWED.test(url)) return res.status(400).json({ error: 'That isn’t a Google Calendar iCal address.' });
  if (!from || !validZone(tz)) return res.status(400).json({ error: 'Missing the date or time zone.' });

  let text;
  try {
    const r = await fetch(url, { redirect: 'error', signal: AbortSignal.timeout(8000) });
    if (r.status === 404 || r.status === 403) return res.status(404).json({ error: 'Google didn’t recognise that address. Copy it again from Calendar settings.' });
    if (!r.ok) return res.status(502).json({ error: 'Google Calendar didn’t answer. Try again in a minute.' });
    text = await r.text();
    if (text.length > MAX_BYTES) return res.status(413).json({ error: 'That calendar is too large to read.' });
  } catch (e) {
    return res.status(502).json({ error: 'Couldn’t reach Google Calendar.' });
  }
  try {
    return res.status(200).json({ days: eventsFor(text, from, days, tz) });
  } catch (e) {
    return res.status(422).json({ error: 'Couldn’t read that calendar.' });
  }
}

export function eventsFor(text, from, days, tz) {
  const cal = new ICAL.Component(ICAL.parse(text));
  cal.getAllSubcomponents('vtimezone').forEach(z => ICAL.TimezoneService.register(z));

  // the local window, as instants: midnight at the start of `from` to midnight after the last day
  const keys = [...Array(days)].map((_, i) => addDays(from, i));
  const winStart = zonedMidnight(keys[0], tz), winEnd = zonedMidnight(addDays(keys[keys.length - 1], 1), tz);
  const out = Object.fromEntries(keys.map(k => [k, []]));

  // masters and their moved instances, matched by UID
  const byUid = new Map(), exceptions = [];
  for (const ve of cal.getAllSubcomponents('vevent')) {
    const ev = new ICAL.Event(ve);
    if (ve.getFirstPropertyValue('status') === 'CANCELLED' && !ev.isRecurrenceException()) continue;
    if (ev.isRecurrenceException()) exceptions.push(ev); else byUid.set(ev.uid, ev);
  }
  for (const ex of exceptions) { const m = byUid.get(ex.uid); if (m) m.relateException(ex); else byUid.set(ex.uid + ex.recurrenceId, ex); }

  const place = (title, loc, start, end, allDay) => {
    if (allDay) {                                        // DATE values: every day it covers
      for (let d = start.toString(); d < end.toString(); d = addDays(d, 1)) if (out[d]) out[d].push({ s: 0, e: 1440, t: title, l: loc, all: true });
      return;
    }
    const a = start.toJSDate(), z = end.toJSDate();
    if (z <= winStart || a >= winEnd) return;
    for (const k of keys) {                              // clip to each local day it touches
      const d0 = zonedMidnight(k, tz), d1 = zonedMidnight(addDays(k, 1), tz);
      if (z <= d0 || a >= d1) continue;
      const s = a < d0 ? 0 : localMinutes(a, tz), e = z > d1 ? 1440 : localMinutes(z, tz) || 1440;
      out[k].push({ s, e: Math.max(e, s + 1), t: title, l: loc, all: false });
    }
  };

  const rangeStart = ICAL.Time.fromJSDate(new Date(winStart.getTime() - 864e5 * 2), true);
  const rangeEnd = ICAL.Time.fromJSDate(winEnd, true);
  for (const ev of byUid.values()) {
    const title = (ev.summary || 'Busy').trim(), loc = (ev.location || '').trim();
    if (!ev.isRecurring()) {
      const end = ev.endDate || ev.startDate;
      place(title, loc, ev.startDate, ev.startDate.isDate && end.compare(ev.startDate) <= 0 ? nextDay(ev.startDate) : end, ev.startDate.isDate);
      continue;
    }
    const it = ev.iterator(); let t, n = 0;
    while ((t = it.next()) && n++ < MAX_REPEATS) {
      if (t.compare(rangeEnd) >= 0) break;
      if (t.compare(rangeStart) < 0) continue;
      const o = ev.getOccurrenceDetails(t), oe = o.item;
      if (oe.component.getFirstPropertyValue('status') === 'CANCELLED') continue;
      place((oe.summary || title).trim(), (oe.location || loc).trim(), o.startDate, o.endDate, o.startDate.isDate);
    }
  }
  for (const k of keys) out[k].sort((x, y) => (y.all - x.all) || x.s - y.s || x.t.localeCompare(y.t));
  return out;
}

// ── dates and zones, without a library ────────────────────────────────────
const safeJSON = s => { try { return JSON.parse(s); } catch { return {}; } };
const validZone = tz => { try { new Intl.DateTimeFormat('en', { timeZone: tz }); return true; } catch { return false; } };
const addDays = (k, n) => { const d = new Date(k + 'T12:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
const nextDay = t => { const c = t.clone(); c.day += 1; return c; };
function parts(date, tz) {
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: tz, hourCycle: 'h23', year: 'numeric', month: '2-digit',
    day: '2-digit', hour: '2-digit', minute: '2-digit' }).formatToParts(date).map(x => [x.type, x.value]));
  return p;
}
const localMinutes = (date, tz) => { const p = parts(date, tz); return (+p.hour) * 60 + (+p.minute); };
// the instant at which a local date begins in a zone (DST-safe: correct the guess by the zone's offset, twice)
function zonedMidnight(key, tz) {
  let t = Date.parse(key + 'T00:00:00Z');
  for (let i = 0; i < 2; i++) {
    const p = parts(new Date(t), tz);
    const asUTC = Date.UTC(+p.year, +p.month - 1, +p.day, +p.hour, +p.minute);
    t -= asUTC - Date.parse(key + 'T00:00:00Z');
  }
  return new Date(t);
}
