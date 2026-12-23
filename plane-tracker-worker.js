// Relay for plane-tracker.html, to be run as a Cloudflare Worker (the free plan is enough).
//
// The free flight-position services don't let web pages on other sites read their data directly.
// This fetches the planes around Porto and passes them on with the header browsers need.
// It only ever asks for this one area, and at most once every 8 seconds however many pages are open.
//
// Setup:
//   1. Sign in at https://dash.cloudflare.com and create a new Worker (starting from "Hello World").
//   2. Replace its code with this file and deploy.
//   3. Copy the Worker's https://….workers.dev address into RELAY near the top of the script in plane-tracker.html.

const SOURCES = [
  { name: 'adsb.lol', url: 'https://api.adsb.lol/v2/point/41.2338/-8.6775/100' },
  { name: 'adsb.fi', url: 'https://opendata.adsb.fi/api/v3/lat/41.2338/lon/-8.6775/dist/100' }
];
const KEEP_MS = 8000;
let last = { time: 0, body: '' };
let pending = null;

async function load() {
  for (const s of SOURCES) {
    try {
      const r = await fetch(s.url, { headers: { 'User-Agent': 'porto-plane-tracker' }, signal: AbortSignal.timeout(5000) });
      if (!r.ok) continue;
      const { ac } = await r.json();
      if (!Array.isArray(ac)) continue;
      last = { time: Date.now(), body: JSON.stringify({ source: s.name, ac }) };
      return;
    } catch (e) { console.log(s.name, String(e)); }
  }
  throw new Error('No source answered');
}

export default {
  async fetch() {
    const headers = { 'Access-Control-Allow-Origin': '*', 'Content-Type': 'application/json', 'Cache-Control': 'no-store' };
    try {
      if (Date.now() - last.time > KEEP_MS) await (pending ??= load().finally(() => { pending = null; }));
      return new Response(last.body, { headers });
    } catch (e) {
      return new Response(JSON.stringify({ error: e.message }), { status: 502, headers });
    }
  }
};
