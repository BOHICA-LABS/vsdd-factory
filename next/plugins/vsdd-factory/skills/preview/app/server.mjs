#!/usr/bin/env node
// The preview server (plan preview.md 3.3, D4, D5, 5.2, 5.3, 5.4): a
// loopback HTTP and WebSocket server that shows the newest screen of the
// session's content directory, tells open pages of a change, records
// clicks, and shows .excalidraw files in a canvas.
//
//   node server.mjs --session <dir> --project <dir> [--idle-ms <n>]
//
// One server per project directory; the record state/server.json names it,
// and it exits when the record no longer names it, after 30 idle minutes,
// or when POST /__preview/stop asks it to.

import crypto from 'node:crypto';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import {
  ASSET_TYPES,
  EVENT_MAX,
  EVENTS_FILE_MAX,
  FILE_MAX,
  IDLE_MS,
  POLL_MS,
  SCREEN_RE,
  VENDOR_PREFIXES,
  endingOf,
  idleExpired,
  isScreenName,
  newest,
} from './lib/rules.mjs';
import {
  clearRecord,
  contentDir,
  depsFile,
  eventsFile,
  probe,
  readRecord,
  stateDir,
  writeRecord,
} from './lib/paths.mjs';
import { computeAcceptKey, decodeFrame, encodeFrame, OPCODES } from './lib/ws.mjs';

const APP_DIR = path.dirname(fileURLToPath(import.meta.url));

// ---- arguments ------------------------------------------------------------

function parseArguments(argv) {
  const options = { session: null, project: null, idleMs: IDLE_MS };
  for (let index = 0; index < argv.length; index += 2) {
    const name = argv[index];
    const value = argv[index + 1];
    if (name === '--session' && value) options.session = value;
    else if (name === '--project' && value) options.project = value;
    else if (name === '--idle-ms' && value && /^\d+$/.test(value)) options.idleMs = Number(value);
    else return null;
  }
  if (
    !options.session ||
    !options.project ||
    !Number.isInteger(options.idleMs) ||
    options.idleMs <= 0
  ) {
    return null;
  }
  return options;
}

const options = parseArguments(process.argv.slice(2));
if (options === null) {
  process.stdout.write('usage: server.mjs --session <dir> --project <dir> [--idle-ms <n>]\n');
  process.exit(2);
}

const SESSION = options.session;
const PROJECT = options.project;
const CONTENT = contentDir(SESSION);
const IDLE_MS_LIMIT = options.idleMs;

// ---- state ----------------------------------------------------------------

const TOKEN = crypto.randomBytes(16).toString('hex');
const clients = new Set(); // {socket, screen}
let lastActivity = Date.now();
let knownScreens = new Map(); // name -> {mtime_ms, size}
let ownSave = null; // {name, mtime_ms, size} of a save the scanner absorbs

function log(value) {
  process.stdout.write(`${JSON.stringify(value)}\n`);
}

// A starting server empties the event file (D6) — after it has won the
// record, so a server that loses the start race leaves a live server's
// events alone. A symlink is not ours to empty (5.3: a regular file or
// nothing); absent is fine, the first event creates it.
function emptyEvents() {
  try {
    const info = fs.lstatSync(eventsFile(SESSION));
    if (info.isFile()) fs.writeFileSync(eventsFile(SESSION), '');
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
  }
}

// ---- name grammar and listing ---------------------------------------------

// One decode of one path segment; a `/`, `\` or NUL left in the name
// refuses (5.4). A `..` needs no refusal of its own: the routes admit a
// decoded name only through isScreenName, which no traversing spelling
// passes, and the grammar's class already bars `/` and `\`.
function decodedSegment(raw) {
  let name;
  try {
    name = decodeURIComponent(raw);
  } catch {
    return null;
  }
  if (name.includes('/') || name.includes('\\') || name.includes('\0')) {
    return null;
  }
  return name;
}

// Valid screens and the ignored entries, per 5.1 row 11: an entry outside
// the grammar is ignored with reason `name`; every other verdict rests on
// an lstat, so a symlink is never read.
function listEntries() {
  let names;
  try {
    names = fs.readdirSync(CONTENT);
  } catch (error) {
    if (error.code === 'ENOENT' || error.code === 'ENOTDIR') return null; // content/ gone: made again below
    throw error;
  }
  const screens = [];
  const ignored = [];
  for (const name of names) {
    const full = path.join(CONTENT, name);
    try {
      if (!isScreenName(name)) {
        ignored.push({ name, reason: 'name' });
        continue;
      }
      const info = fs.lstatSync(full);
      if (!info.isFile()) {
        ignored.push({ name, reason: 'kind' });
        continue;
      }
      if (info.size > FILE_MAX) {
        ignored.push({ name, reason: 'size' });
        continue;
      }
      screens.push({ name, mtime_ms: info.mtimeMs, size: info.size });
    } catch (error) {
      // Gone between readdir and lstat: the next tick settles it. A
      // symlink loop is not a regular file; the unreadable codes of
      // row 11 are a listing verdict. Anything else is a fault.
      if (error.code === 'ENOENT') continue;
      if (error.code === 'ELOOP') {
        ignored.push({ name, reason: 'kind' });
        continue;
      }
      if (error.code === 'EACCES' || error.code === 'EIO') {
        ignored.push({ name, reason: 'unreadable' });
        continue;
      }
      throw error;
    }
  }
  return { screens, ignored };
}

// The newest valid screen of a fresh listing, or null; content/ gone is
// made again and answers as no screen (5.1 row 10).
function screensScan() {
  let listing = listEntries();
  if (listing === null) {
    try {
      fs.mkdirSync(CONTENT, { recursive: true });
    } catch (error) {
      // The waiting page answers even with no directory. EEXIST: content/
      // has been replaced by a regular file — the remake waits until it
      // is gone, and the server lives on (WR-preview-C2-3, 5.1 row 10).
      if (!['EACCES', 'EPERM', 'EROFS', 'ENOTDIR', 'EEXIST'].includes(error.code)) throw error;
    }
    listing = listEntries();
    if (listing === null) return { screens: [], ignored: [] };
  }
  return listing;
}

// ---- response plumbing ------------------------------------------------------

function sendBytes(response, status, contentType, body) {
  response.writeHead(status, { 'Content-Type': contentType });
  response.end(body);
}

function sendPage(response, html) {
  sendBytes(response, 200, 'text/html; charset=utf-8', html);
}

function sendNotFound(response) {
  sendBytes(response, 404, 'text/plain; charset=utf-8', 'Not found\n');
}

function sendForbidden(response) {
  sendBytes(response, 403, 'text/plain; charset=utf-8', 'Forbidden\n');
}

function sendMethodNotAllowed(response) {
  response.writeHead(405, { 'Content-Type': 'text/plain; charset=utf-8', Allow: 'GET, POST' });
  response.end('Method not allowed\n');
}

// Serve a session file that has passed the grammar: read with a size cap,
// an unreadable file answers 404 (5.1 row 11).
function readFileCapped(full) {
  const info = fs.lstatSync(full);
  if (!info.isFile() || info.size > FILE_MAX) return null;
  const handle = fs.openSync(full, 'r');
  try {
    return fs.readFileSync(handle);
  } finally {
    fs.closeSync(handle);
  }
}

// ---- pages ------------------------------------------------------------------

const WEB = path.join(APP_DIR, 'web');
const pageCache = new Map();
function readAsset(name) {
  if (!pageCache.has(name)) pageCache.set(name, fs.readFileSync(path.join(WEB, name), 'utf8'));
  return pageCache.get(name);
}

const HELPER = readAsset('helper.js');

// Inject the page helper: `window.__PREVIEW_SCREEN__` is the screen whose
// page this is — the concrete name also at `/`, so an event line records
// which screen was shown — and `window.__PREVIEW_ROOT__` marks a page
// served at `/`, which reloads on every change (3.3, test 19).
function injectHelper(html, screenName, root) {
  const injection =
    `<script>window.__PREVIEW_SCREEN__=${JSON.stringify(screenName)};` +
    `window.__PREVIEW_ROOT__=${root ? 'true' : 'false'};</script>\n` +
    `<script>\n${HELPER}\n</script>`;
  const lower = html.toLowerCase();
  const at = lower.lastIndexOf('</body>');
  if (at >= 0) {
    return `${html.slice(0, at)}${injection}\n${html.slice(at)}`;
  }
  return `${html}\n${injection}`;
}

function isFullDocument(html) {
  const trimmed = html.replace(/^[ \t\r\n]+/, '').toLowerCase();
  return trimmed.startsWith('<!doctype') || trimmed.startsWith('<html');
}

// The replacement is passed as a function, so `$`-sequences of a screen's
// text (`$$`, `$$&`, `$$'`) are shown as written (test 20).
function frameHtml(content) {
  return readAsset('frame.html').replace('<!-- CONTENT -->', () => content);
}

function waitingPage(response) {
  const html = injectHelper(
    readAsset('notice.html')
      .replaceAll('__TITLE__', () => 'Preview')
      .replaceAll('__TEXT__', () => 'Waiting for the first screen.'),
    '/',
    true,
  );
  sendPage(response, html);
}

function noticePage(response, title, text, name, root) {
  const html = injectHelper(
    readAsset('notice.html')
      .replaceAll('__TITLE__', () => title)
      .replaceAll('__TEXT__', () => text),
    name,
    root === true,
  );
  sendPage(response, html);
}

// The canvas page: the vendored browser builds, the asset path set before
// the three scripts load (test 27), viewer.js inline, and the page helper
// injected — its saves travel over the helper's WebSocket.
function viewerPage(response, name, root) {
  let deps;
  try {
    deps = fs.readFileSync(depsFile(SESSION), 'utf8').trim().split('\n')[0];
  } catch (error) {
    if (!['ENOENT', 'ENOTDIR', 'EACCES'].includes(error.code)) throw error;
    deps = '';
  }
  if (!deps || !fs.existsSync(path.join(deps, 'node_modules'))) {
    noticePage(
      response,
      'Diagrams are not installed',
      'Diagrams (.excalidraw) cannot be shown: the viewer packages are not installed. ' +
        'Run /vsdd-factory:preview start again.',
      name,
      root, // a not-installed page at / is still a root page (WR-preview-C1-1)
    );
    return;
  }
  const html = readAsset('viewer.html')
    .replaceAll('__VIEWER__', () => readAsset('viewer.js'))
    .replaceAll('__SCREEN__', () => JSON.stringify(name))
    .replaceAll('__DRAWING__', () => JSON.stringify(`/drawing/${name}`))
    .replaceAll('__VENDOR__', () => '/vendor');
  sendPage(response, injectHelper(html, name, root));
}

// ---- the HTTP routes ---------------------------------------------------------

function hostAllowed(header) {
  return header === `127.0.0.1:${PORT}` || header === `localhost:${PORT}`;
}

let PORT = 0;

function handleRequest(request, response) {
  lastActivity = Date.now();
  const hostHeader = request.headers.host;
  if (!hostAllowed(hostHeader)) {
    sendForbidden(response);
    return;
  }

  const url = new URL(request.url, 'http://127.0.0.1/');
  const pathname = url.pathname;
  const method = request.method ?? 'GET';

  if (method !== 'GET' && !(method === 'POST' && pathname === '/__preview/stop')) {
    sendMethodNotAllowed(response);
    return;
  }

  if (pathname === '/') {
    const screen = newest(screensScan().screens);
    if (screen === null) {
      waitingPage(response);
      return;
    }
    serveScreen(response, screen.name, true);
    return;
  }

  if (pathname === '/__preview/screens') {
    const listing = screensScan();
    sendBytes(response, 200, 'application/json', JSON.stringify({
      screens: listing.screens.map(({ name, mtime_ms, size }) => ({ name, mtime_ms, size })),
      ignored: listing.ignored,
    }));
    return;
  }

  if (pathname === '/__preview/identity') {
    if (request.headers['x-preview-token'] !== TOKEN) {
      sendForbidden(response);
      return;
    }
    sendBytes(response, 200, 'application/json', JSON.stringify({ pid: process.pid }));
    return;
  }

  if (pathname === '/__preview/stop' && method === 'POST') {
    if (request.headers['x-preview-token'] !== TOKEN) {
      sendForbidden(response);
      return;
    }
    sendBytes(response, 200, 'application/json', JSON.stringify({ pid: process.pid }));
    shutdown('stop');
    return;
  }

  if (pathname.startsWith('/screen/')) {
    const name = decodedSegment(pathname.slice('/screen/'.length));
    if (name === null || !isScreenName(name)) {
      sendNotFound(response);
      return;
    }
    serveScreen(response, name, false);
    return;
  }

  if (pathname.startsWith('/files/')) {
    const name = decodedSegment(pathname.slice('/files/'.length));
    const extension = path.extname(name ?? '').toLowerCase();
    // An asset is not a screen: the character rule (SCREEN_RE) with an
    // asset extension, no ending of the screen grammar required.
    if (name === null || !SCREEN_RE.test(name) || !ASSET_TYPES.includes(extension)) {
      sendNotFound(response);
      return;
    }
    let bytes;
    try {
      bytes = readFileCapped(path.join(CONTENT, name));
    } catch (error) {
      if (!['ENOENT', 'EACCES', 'EIO'].includes(error.code)) throw error;
      bytes = null;
    }
    if (bytes === null) {
      sendNotFound(response);
      return;
    }
    sendBytes(response, 200, mimeOf(name), bytes);
    return;
  }

  if (pathname.startsWith('/drawing/')) {
    const name = decodedSegment(pathname.slice('/drawing/'.length));
    if (name === null || !isScreenName(name) || endingOf(name) !== '.excalidraw') {
      sendNotFound(response);
      return;
    }
    let bytes;
    try {
      bytes = readFileCapped(path.join(CONTENT, name));
    } catch (error) {
      if (!['ENOENT', 'EACCES', 'EIO'].includes(error.code)) throw error;
      bytes = null;
    }
    if (bytes === null) {
      sendNotFound(response);
      return;
    }
    sendBytes(response, 200, 'application/json', bytes);
    return;
  }

  if (pathname.startsWith('/vendor/')) {
    serveVendor(response, pathname.slice('/vendor/'.length));
    return;
  }

  sendNotFound(response);
}

// Serve one screen; `root` marks a page served at `/` (3.3). Absent, not
// a regular file, or over the cap: 404 (5.1 row 11).
function serveScreen(response, name, root) {
  const full = path.join(CONTENT, name);
  let bytes;
  try {
    bytes = readFileCapped(full);
  } catch (error) {
    if (!['ENOENT', 'EACCES', 'EIO'].includes(error.code)) throw error;
    bytes = null;
  }
  if (bytes === null) {
    sendNotFound(response); // absent, not a regular file, or over the cap
    return;
  }
  if (endingOf(name) === '.excalidraw') {
    viewerPage(response, name, root);
    return;
  }
  let html = bytes.toString('utf8');
  const framed = !isFullDocument(html);
  if (framed) html = frameHtml(html);
  html = injectHelper(html, name, root === true);
  sendPage(response, html);
}

function serveVendor(response, rawRelative) {
  let relative;
  try {
    relative = decodeURIComponent(rawRelative);
  } catch {
    sendNotFound(response);
    return;
  }
  const prefix = VENDOR_PREFIXES.find((candidate) => relative.startsWith(candidate));
  if (prefix === undefined) {
    sendNotFound(response);
    return;
  }
  if (relative.includes('\\') || relative.includes('\0') || relative.includes('..')) {
    sendNotFound(response);
    return;
  }
  let deps;
  try {
    deps = fs.readFileSync(depsFile(SESSION), 'utf8').trim().split('\n')[0];
  } catch (error) {
    if (!['ENOENT', 'ENOTDIR', 'EACCES'].includes(error.code)) throw error;
    sendNotFound(response);
    return;
  }
  const full = path.join(deps, 'node_modules', relative);
  const rootClaim = path.join(deps, 'node_modules', prefix.replace(/\/$/, ''));
  // The comparison is on resolved paths: the deps line may be reached
  // through a symlink (a symlinked data directory, or ~/.claude under
  // /var on macOS), so the root is taken by realpath as well and a missing
  // prefix answers 404 (WR-preview-C1-3).
  let realFull;
  let rootReal;
  try {
    rootReal = fs.realpathSync(rootClaim);
    realFull = fs.realpathSync(full);
  } catch (error) {
    if (!['ENOENT', 'ENOTDIR', 'EACCES', 'EIO', 'ELOOP'].includes(error.code)) throw error;
    sendNotFound(response);
    return;
  }
  if (realFull !== rootReal && !realFull.startsWith(`${rootReal}${path.sep}`)) {
    sendNotFound(response);
    return;
  }
  let info;
  try {
    info = fs.statSync(realFull);
  } catch (error) {
    if (!['ENOENT', 'EACCES', 'EIO'].includes(error.code)) throw error;
    sendNotFound(response);
    return;
  }
  if (!info.isFile() || info.size > FILE_MAX) {
    sendNotFound(response);
    return;
  }
  sendBytes(response, 200, mimeOf(realFull), fs.readFileSync(realFull));
}

// The mime table: the two screen endings, then one entry per extension of
// ASSET_TYPES (rules.mjs owns the list), so what /files/ admits and what
// this table spells cannot drift apart.
const ASSET_MIME = {
  png: 'image/png',
  jpg: 'image/jpeg',
  jpeg: 'image/jpeg',
  gif: 'image/gif',
  svg: 'image/svg+xml',
  webp: 'image/webp',
  css: 'text/css; charset=utf-8',
  js: 'application/javascript',
  json: 'application/json',
  woff2: 'font/woff2',
};

const MIME_TYPES = ASSET_TYPES.reduce(
  (table, extension) => {
    table[extension] = ASSET_MIME[extension.slice(1)] ?? 'application/octet-stream';
    return table;
  },
  { '.html': 'text/html; charset=utf-8', '.excalidraw': 'application/json' },
);

function mimeOf(name) {
  return MIME_TYPES[path.extname(name).toLowerCase()] ?? 'application/octet-stream';
}

// ---- WebSocket ------------------------------------------------------------

const ALLOWED_ORIGINS = () => [`http://127.0.0.1:${PORT}`, `http://localhost:${PORT}`];

// A refused upgrade: answered 403 and closed, so a client sees the
// refusal even when it waits for a handshake.
function refuseUpgrade(socket) {
  try {
    socket.write('HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n');
  } catch {
    // the close below is the answer
  }
  socket.destroy();
}

function handleUpgrade(request, socket) {
  lastActivity = Date.now();
  // The host is checked first (B1): an allowed Origin of a foreign Host
  // is no passage. Every refusal is answered 403, so a waiting client
  // sees the refusal (test 23).
  if (!hostAllowed(request.headers.host)) {
    refuseUpgrade(socket);
    return;
  }
  const url = new URL(request.url, 'http://127.0.0.1/');
  if (url.pathname !== '/__preview/ws') {
    refuseUpgrade(socket);
    return;
  }
  const origin = request.headers.origin;
  if (!origin || !ALLOWED_ORIGINS().includes(origin)) {
    refuseUpgrade(socket); // no Origin, no page of this server (test 23)
    return;
  }
  // The screen is held to the grammar: only `/` or a screen's name, so an
  // event line's screen is always a name of content/ (test 23).
  const rawScreen = (url.searchParams.get('screen') ?? '/').slice(0, 200);
  if (rawScreen !== '/' && !isScreenName(rawScreen)) {
    refuseUpgrade(socket);
    return;
  }
  const screen = rawScreen;
  const key = request.headers['sec-websocket-key'];
  if (!key) {
    refuseUpgrade(socket);
    return;
  }
  socket.write(
    'HTTP/1.1 101 Switching Protocols\r\n' +
      'Upgrade: websocket\r\n' +
      'Connection: Upgrade\r\n' +
      `Sec-WebSocket-Accept: ${computeAcceptKey(key)}\r\n\r\n`,
  );
  const client = { socket, screen };
  clients.add(client);

  let buffer = Buffer.alloc(0);
  socket.on('data', (chunk) => {
    buffer = Buffer.concat([buffer, chunk]);
    for (;;) {
      let frame;
      try {
        frame = decodeFrame(buffer);
      } catch (error) {
        socket.destroy(); // over the cap, unmasked, malformed (5.1 row 12)
        clients.delete(client);
        log({ type: 'socket-closed', reason: `${error.code}: ${error.message}` });
        return;
      }
      if (frame === null) break;
      buffer = buffer.subarray(frame.bytesConsumed);
      if (frame.opcode === OPCODES.TEXT) {
        handlePageMessage(client, frame.payload);
      } else if (frame.opcode === OPCODES.CLOSE) {
        socket.end(encodeFrame(OPCODES.CLOSE, Buffer.alloc(0)));
        clients.delete(client);
        return;
      } else if (frame.opcode === OPCODES.PING) {
        socket.write(encodeFrame(OPCODES.PONG, frame.payload));
      } else if (frame.opcode !== OPCODES.PONG) {
        socket.destroy();
        clients.delete(client);
        return;
      }
    }
  });
  socket.on('close', () => clients.delete(client));
  socket.on('error', () => clients.delete(client));
}

function broadcast(message) {
  const frame = encodeFrame(OPCODES.TEXT, Buffer.from(JSON.stringify(message)));
  for (const client of clients) {
    try {
      client.socket.write(frame);
    } catch {
      clients.delete(client);
    }
  }
}

// ---- page messages ---------------------------------------------------------

// One JSON object a text frame (3.3); anything else is dropped and logged
// (5.1 row 13). Unknown keys are dropped, not copied (test 24).
function handlePageMessage(client, payload) {
  lastActivity = Date.now();
  let value;
  try {
    value = JSON.parse(payload.toString('utf8'));
  } catch {
    log({ type: 'dropped', reason: 'not one JSON object' });
    return;
  }
  if (value === null || typeof value !== 'object' || Array.isArray(value)) {
    log({ type: 'dropped', reason: 'not one JSON object' });
    return;
  }

  if ((value.type === 'click' || value.type === 'choice') && typeof value.choice === 'string') {
    if (payload.length > EVENT_MAX) {
      log({ type: 'dropped', reason: 'over EVENT_MAX' });
      return;
    }
    appendEvent({
      ts: new Date().toISOString(),
      screen: client.screen,
      type: value.type,
      choice: value.choice,
      text: typeof value.text === 'string' ? value.text : null,
      id: typeof value.id === 'string' ? value.id : null,
    });
    return;
  }

  if (value.type === 'drawing') {
    const reason = saveDrawing(value);
    if (reason !== null) log({ type: 'dropped', reason });
    return;
  }

  log({ type: 'dropped', reason: 'outside the message forms' });
}

function appendEvent(line) {
  const full = eventsFile(SESSION); // paths.mjs owns the name (WR-preview-15)
  try {
    const info = fs.lstatSync(full);
    if (!info.isFile() || info.size >= EVENTS_FILE_MAX) {
      log({ type: 'dropped', reason: 'events file full or not a regular file' });
      return;
    }
  } catch (error) {
    if (error.code !== 'ENOENT') throw error; // absent: the append creates it
  }
  fs.appendFileSync(full, `${JSON.stringify(line)}\n`);
}

// Replace a drawing whole (5.3): the name in the grammar ending
// .excalidraw, the target by lstat an existing regular file, the json an
// object at most FILE_MAX, written as a dot-file and renamed. The answer
// is a reason when nothing was written.
function saveDrawing(value) {
  if (typeof value.name !== 'string') return 'drawing without a name';
  if (endingOf(value.name) !== '.excalidraw' || !SCREEN_RE.test(value.name)) {
    return 'drawing name outside the grammar';
  }
  if (value.json === null || typeof value.json !== 'object' || Array.isArray(value.json)) {
    return 'drawing json is no object';
  }
  let text;
  try {
    text = JSON.stringify(value.json, null, 2);
  } catch {
    return 'drawing json cannot be serialised';
  }
  if (Buffer.byteLength(text, 'utf8') > FILE_MAX) {
    return 'drawing json over FILE_MAX';
  }
  const target = path.join(CONTENT, value.name);
  try {
    const info = fs.lstatSync(target);
    if (!info.isFile()) return 'drawing target is not a regular file';
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
    return 'drawing target is absent';
  }
  const temporary = path.join(CONTENT, `.${value.name}.tmp-${process.pid}`);
  fs.writeFileSync(temporary, text);
  fs.renameSync(temporary, target);
  ownSave = { name: value.name, mtime_ms: fs.statSync(target).mtimeMs, size: Buffer.byteLength(text, 'utf8') };
  return null;
}

// ---- the poll tick ------------------------------------------------------------

function tick() {
  // The record must still name this server (D4).
  const record = readRecord(SESSION);
  if (record === null || record.token !== TOKEN) {
    process.exit(0);
  }
  // A change of a screen: compared by name, size and time, never fs.watch
  // (D5). The server's own save is absorbed silently (test 26).
  const listing = screensScan();
  const fresh = new Map(listing.screens.map((entry) => [entry.name, entry]));
  let changed = false;
  const changedNames = [];
  for (const [name, entry] of fresh) {
    const before = knownScreens.get(name);
    if (!before || before.mtime_ms !== entry.mtime_ms || before.size !== entry.size) {
      if (
        ownSave !== null &&
        ownSave.name === name &&
        Math.abs(ownSave.mtime_ms - entry.mtime_ms) < 50 &&
        ownSave.size === entry.size
      ) {
        ownSave = null; // our own save: no announcement
        continue;
      }
      changed = true;
      changedNames.push(name);
    }
  }
  for (const name of knownScreens.keys()) {
    if (!fresh.has(name)) {
      changed = true;
      changedNames.push(name);
    }
  }
  knownScreens = fresh;
  if (changed) {
    lastActivity = Date.now();
    for (const name of changedNames) broadcast({ type: 'changed', name });
  }
  if (idleExpired(lastActivity, Date.now(), IDLE_MS_LIMIT)) {
    shutdown('idle');
  }
}

// ---- shutdown ------------------------------------------------------------------

let shuttingDown = false;
function shutdown(reason) {
  if (shuttingDown) return;
  shuttingDown = true;
  log({ type: 'server-stopped', reason });
  clearRecord(SESSION, TOKEN); // only when the record still bears our token
  for (const client of clients) {
    try {
      client.socket.destroy();
    } catch {
      // it is going away either way
    }
  }
  server.close(() => process.exit(0));
  setTimeout(() => process.exit(0), 2000).unref();
}

// ---- start -----------------------------------------------------------------------

fs.mkdirSync(CONTENT, { recursive: true });
fs.mkdirSync(stateDir(SESSION), { recursive: true });

const server = http.createServer(handleRequest);
server.on('upgrade', handleUpgrade);

server.listen(0, '127.0.0.1', async () => {
  PORT = server.address().port;
  // A live server of this session stays: the younger leaves (D4). A stale
  // record is replaced by the write below.
  const existing = readRecord(SESSION);
  if (existing !== null && existing.token !== TOKEN && (await probe(existing)) !== null) {
    log({ type: 'lost-race', pid: existing.pid });
    server.close(() => process.exit(0));
    return;
  }
  writeRecord(SESSION, {
    pid: process.pid,
    port: PORT,
    token: TOKEN,
    url: `http://localhost:${PORT}`,
    project: PROJECT,
  });
  // Won the record: now the event file is ours to empty (D6, D4).
  emptyEvents();
  log({ type: 'server-started', pid: process.pid, port: PORT });
  const ticker = setInterval(tick, POLL_MS);
  ticker.unref();
});

process.on('SIGTERM', () => shutdown('sigterm'));
process.on('SIGINT', () => shutdown('sigint'));
