// The one home of the preview's constants and pure predicates
// (plan preview.md 3.3, "One home"): no other file of the app restates a
// number or a name that lives here.

// A screen or asset name: 1 to 100 characters of letters, digits, '.', '_',
// '-', starting with a letter or digit. The endings are checked separately,
// so the regular expression stays one home for the character rule.
export const SCREEN_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$/;

// The endings a screen may have (a file of either serves at /screen/<name>).
export const SCREEN_ENDINGS = ['.html', '.excalidraw'];

// The ending of `name`, or null.
export function endingOf(name) {
  if (name.endsWith('.excalidraw')) return '.excalidraw';
  if (name.endsWith('.html')) return '.html';
  return null;
}

// The one answer to "may this name be a screen?", for the listing and for
// every route and message that carries a name (plan preview.md "One
// home"). Nothing else of the app answers the question by other means.
export function isScreenName(name) {
  return (
    typeof name === 'string' &&
    SCREEN_RE.test(name) &&
    SCREEN_ENDINGS.includes(endingOf(name))
  );
}

// Extensions served by /files/<name>; nothing else of content/ is served.
export const ASSET_TYPES = [
  '.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp',
  '.css', '.js', '.json', '.woff2',
];

// The only paths served under /vendor/, always under <deps>/node_modules/.
export const VENDOR_PREFIXES = [
  'react/umd/',
  'react-dom/umd/',
  '@excalidraw/excalidraw/dist/',
];

// Byte and millisecond caps. FILE_MAX caps a served or saved file of
// content/, FRAME_MAX one WebSocket frame, EVENT_MAX one page message,
// EVENTS_FILE_MAX the event log. POLL_MS is the server's tick, IDLE_MS the
// idle limit (the spec's 30 minutes), READY_MS how long the command waits
// for a spawned server, STOP_MS how long stop waits for the port to close,
// PROBE_MS the identity probe's budget, INSTALL_MS npm's.
export const FILE_MAX = 5242880;
export const FRAME_MAX = 6291456;
export const EVENT_MAX = 4096;
export const EVENTS_FILE_MAX = 1048576;
export const POLL_MS = 250;
export const IDLE_MS = 1800000;
export const READY_MS = 20000;
export const STOP_MS = 10000;
export const PROBE_MS = 2000;
export const INSTALL_MS = 75000;
export const NODE_MIN = 20;

// The newest entry of a listing, time first, name breaking a tie so the
// answer never depends on the directory's order. `entries` is a list of
// {name, mtime_ms, ...}; the return is that entry, or null for none.
export function newest(entries) {
  if (!Array.isArray(entries) || entries.length === 0) return null;
  const sorted = [...entries].sort((a, b) => {
    if (b.mtime_ms !== a.mtime_ms) return b.mtime_ms - a.mtime_ms;
    return a.name < b.name ? -1 : a.name > b.name ? 1 : 0;
  });
  return sorted[0];
}

// True when the idle limit is passed: strictly more than `limit`
// milliseconds have gone since `last`. The idle test is exclusive so a
// server idled for exactly the limit is still alive (test 28).
export function idleExpired(last, now, limit) {
  return now - last > limit;
}

// True when a Node.js version string satisfies the floor: `19.9.0` no,
// `20.0.0` and `24.21.0` yes, anything without a leading number no.
export function nodeOk(version) {
  const match = /^v?(\d+)/.exec(String(version ?? '').trim());
  if (!match) return false;
  return Number(match[1]) >= NODE_MIN;
}
