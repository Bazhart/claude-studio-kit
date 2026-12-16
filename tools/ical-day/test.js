// node test.js: checks recurrence, a moved instance, all-day events and a cross-midnight event.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import { eventsFor } from './api/calendar.js';

const ics = fs.readFileSync(new URL('./examples/sample.ics', import.meta.url), 'utf8');
const d = eventsFor(ics, '2027-01-04', 3, 'Europe/Paris');
assert.deepEqual(Object.keys(d), ['2027-01-04', '2027-01-05', '2027-01-06']);
assert.equal(d['2027-01-04'].find((e) => e.t === 'Team standup').s, 9 * 60 + 30);
assert.equal(d['2027-01-05'].find((e) => e.t.startsWith('Team standup')).t, 'Team standup (moved)');
assert.equal(d['2027-01-05'].find((e) => e.t.startsWith('Team standup')).s, 11 * 60);
assert.ok(d['2027-01-06'][0].all && d['2027-01-06'][0].t === 'Studio day');
const late = d['2027-01-04'].find((e) => e.t === 'Late session');   // 23:00–24:00 Paris, then continues
assert.equal(late.s, 23 * 60); assert.equal(late.e, 1440);
assert.equal(d['2027-01-05'].find((e) => e.t === 'Late session').e, 90);
console.log('ical-day: all tests passed');
