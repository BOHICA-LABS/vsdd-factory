#!/usr/bin/env node
// The preview command (plan preview.md 3.2): start, stop or status, one
// JSON object on stdout, exit 0, 1 or 2.
//
//   node preview.mjs <start|stop|status> [--project <dir>] [--data <dir>]
//
// Every path prints exactly one JSON line with the twelve keys of
// `result`; refusals name the case in `message` and exit 2.

import { spawn } from 'node:child_process';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { NODE_MIN, POLL_MS, READY_MS, STOP_MS, nodeOk } from './lib/rules.mjs';
import {
  baseDir,
  contentDir,
  depsFile,
  eventsFile,
  isDirectory,
  isFile,
  logFile,
  probe,
  readRecord,
  sessionDir,
} from './lib/paths.mjs';
import { dataDirFault, ensureDeps } from './lib/install.mjs';

const APP_DIR = path.dirname(fileURLToPath(import.meta.url));

// ---- the result ---------------------------------------------------------

// The statuses that are a success (3.2's table); every other status —
// failed, refused, usage — is a failure. `ok` is derived, never carried.
const OK_STATUSES = new Set([
  'started',
  'already_running',
  'stopped',
  'not_running',
  'running',
]);

function result(status, fields) {
  const line = {
    ok: OK_STATUSES.has(status),
    command: fields.command ?? null,
    status,
    message: fields.message ?? null,
    url: fields.url ?? null,
    pid: fields.pid ?? null,
    project: fields.project ?? null,
    session_dir: fields.session_dir ?? null,
    screen_dir: fields.screen_dir ?? null,
    events_file: fields.events_file ?? null,
    viewer: fields.viewer ?? null,
    viewer_reason: fields.viewer_reason ?? null,
  };
  process.stdout.write(`${JSON.stringify(line)}\n`);
  return line;
}

function refused(command, message) {
  result('refused', { command, message }); // all from `url` on: null
  process.exit(2);
}

function usage(command, message) {
  result('usage', { command, message });
  process.exit(2);
}

function done(fields) {
  result(fields.status, fields);
  process.exit(0);
}

function failed(fields) {
  result('failed', fields);
  process.exit(1);
}

// ---- messages ---------------------------------------------------------------

const M1 = (url, screenDir, running) =>
  running
    ? `Preview is already running at ${url}. Write each screen as a new .html or .excalidraw file in ${screenDir}.`
    : `Preview is at ${url}. Write each screen as a new .html or .excalidraw file in ${screenDir}.`;

// Added to M1 whenever `viewer` is `missing` (3.2, test 16).
const M2 = (reason) =>
  ` Diagrams (.excalidraw) cannot be shown: ${reason}. Run /vsdd-factory:preview start again once that is fixed.`;

const M3 = (project) =>
  `No preview server is running for ${project}. Start one with /vsdd-factory:preview start.`;

const M4 = (pid) => `The preview server (pid ${pid}) did not stop. End it with: kill ${pid}`;

const M5 = (base) =>
  `${base} is not a private directory of this user. Remove it, or start Claude Code with TMPDIR set to a private directory, then run /vsdd-factory:preview start again.`;

const M6 = (version) =>
  `Preview needs Node.js ${NODE_MIN} or later; this is ${version}.`;

// ---- arguments ----------------------------------------------------------------

// The verb comes first in the line, and is parsed first, so a usage error
// further along still names the verb when the verb is known (3.2).
function parseArguments(argv) {
  const parsed = { verb: null, project: null, data: null, error: null, unknownVerb: false };
  let rest = argv;
  if (argv.length > 0 && !argv[0].startsWith('--')) {
    parsed.verb = argv[0];
    rest = argv.slice(1);
    if (!['start', 'stop', 'status'].includes(parsed.verb)) {
      parsed.error = `unknown verb ${parsed.verb}`;
      parsed.unknownVerb = true;
      return parsed;
    }
  }
  const positional = [];
  for (let index = 0; index < rest.length; index += 1) {
    const value = rest[index];
    if (value === '--project' || value === '--data') {
      const next = rest[index + 1];
      if (next === undefined) {
        parsed.error = `${value} needs a value`;
        return parsed;
      }
      if (value === '--project') parsed.project = next;
      else parsed.data = next;
      index += 1;
    } else if (value.startsWith('--')) {
      parsed.error = `unknown option ${value}`;
      return parsed;
    } else {
      positional.push(value);
    }
  }
  if (positional.length > 0) {
    parsed.error = 'one verb only: start, stop or status';
    return parsed;
  }
  if (parsed.verb === null) parsed.verb = 'start';
  if (parsed.project === '') {
    parsed.error = '--project needs a non-empty path';
    return parsed;
  }
  if (parsed.data !== null && parsed.verb !== 'start') {
    parsed.error = '--data goes with start only';
    return parsed;
  }
  return parsed;
}

// ---- environment ------------------------------------------------------------

// The base is this user's private directory: a symlink, another user's, or
// open to group or other is refused with M5 (5.1 row 3). The proof is an
// lstat: a symlinked base is refused before any read.
function privateBaseProved(base, command) {
  let info;
  try {
    info = fs.lstatSync(base);
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
    try {
      fs.mkdirSync(base, { mode: 0o700, recursive: true });
      info = fs.lstatSync(base);
    } catch (made) {
      refused(command, `the session directory cannot be made (${made.code ?? 'unknown'})`);
    }
  }
  if (!info.isDirectory() || info.uid !== process.getuid() || (info.mode & 0o077) !== 0) {
    refused(command, M5(base));
  }
  return base;
}

function ensurePrivateBase(command) {
  return privateBaseProved(baseDir(), command);
}

// The proof of rows 1 and 3 for stop and status: the floor, and the base
// when it exists — proved, but never made, for without a base no server
// of ours lives there and not_running is the answer (5.1 rows 1, 3).
function baseOfStopped(command) {
  if (!nodeOk(process.version)) {
    refused(command, M6(process.version));
  }
  const base = baseDir();
  try {
    const info = fs.lstatSync(base);
    if (!info.isDirectory() || info.uid !== process.getuid() || (info.mode & 0o077) !== 0) {
      refused(command, M5(base));
    }
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
  }
  return base;
}

function ensureSession(command, projectPath) {
  ensurePrivateBase(command);
  const session = sessionDir(projectPath);
  try {
    fs.mkdirSync(session, { mode: 0o700, recursive: true });
    fs.mkdirSync(contentDir(session), { recursive: true });
    fs.mkdirSync(path.dirname(logFile(session)), { recursive: true });
  } catch (error) {
    refused(command, `the session directory cannot be made (${error.code ?? 'unknown'})`);
  }
  return session;
}

// ---- the viewer fields -------------------------------------------------------

function depsTarget(session) {
  try {
    const line = fs.readFileSync(depsFile(session), 'utf8').trim().split('\n')[0];
    return line || null;
  } catch (error) {
    if (['ENOENT', 'ENOTDIR', 'EACCES'].includes(error.code)) return null;
    throw error;
  }
}

function depsUsable(target) {
  return (
    target !== null &&
    isDirectory(path.join(target, 'node_modules')) &&
    isFile(path.join(target, 'node_modules', 'react', 'umd', 'react.production.min.js'))
  );
}

// `viewer` is installed when state/deps names a usable directory;
// otherwise missing, with the reason of this call's install attempt (5.1
// row 8): `ensureDeps` answers a reason for every failure. A fault of the
// check itself gets the install's one rule (WR-preview-C1-2): a coded
// error whose path lies under the data directory the deps line names
// becomes the closed reason, so a start against an unreadable data
// directory answers one JSON line, never a trace; anything else is a fault.
function viewerFields(session, installOutcome) {
  const target = depsTarget(session);
  if (target !== null) {
    try {
      if (depsUsable(target)) {
        return { viewer: 'installed', viewer_reason: null };
      }
    } catch (error) {
      const code = dataDirFault(error, path.dirname(path.dirname(target)));
      if (code === null) throw error;
      return {
        viewer: 'missing',
        viewer_reason: `the data directory cannot be written (${code})`,
      };
    }
  }
  return { viewer: 'missing', viewer_reason: installOutcome.reason };
}

function writeDepsLine(session, depsDir) {
  const final = depsFile(session);
  const temporary = path.join(path.dirname(final), `.deps.tmp-${process.pid}`);
  fs.writeFileSync(temporary, `${depsDir}\n`);
  fs.renameSync(temporary, final);
}

// M1, with M2 appended whenever this call leaves the viewer missing (3.2).
function messageFor(url, screenDir, running, viewer) {
  const base = M1(url, screenDir, running);
  return viewer.viewer === 'missing' ? base + M2(viewer.viewer_reason) : base;
}

// ---- waiting -------------------------------------------------------------------

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function waitForReady(session, child, limitMs) {
  const started = Date.now();
  for (;;) {
    const record = readRecord(session);
    if (record !== null) {
      const live = await probe(record);
      if (live !== null) {
        // The record answers. Its own child reports started; a record of
        // another start won at the same time is adopted (5.2: the later
        // writer stays, both commands succeed, one process remains).
        return { record, started: record.pid === child.pid };
      }
    }
    if (
      (child.exitCode !== null || child.signalCode !== null) &&
      record === null
    ) {
      return null; // it died before it could write its record (5.1 row 6)
    }
    if (Date.now() - started > limitMs) return null;
    await sleep(50);
  }
}

async function portAnswers(port) {
  return new Promise((resolve) => {
    const request = http.request(
      {
        host: '127.0.0.1',
        port,
        path: '/__preview/identity',
        method: 'GET',
        timeout: 500,
        headers: { Host: `127.0.0.1:${port}` },
      },
      (response) => {
        response.resume();
        resolve(true);
      },
    );
    request.on('error', (error) => resolve(error.code !== 'ECONNREFUSED'));
    request.on('timeout', () => {
      request.destroy();
      resolve(true);
    });
    request.end();
  });
}

async function waitPortClosed(port, limitMs) {
  const started = Date.now();
  for (;;) {
    if (!(await portAnswers(port))) return true;
    if (Date.now() - started > limitMs) return false;
    await sleep(50);
  }
}

// ---- the verbs --------------------------------------------------------------------

async function doStart(command, projectPath, dataDir) {
  if (!nodeOk(process.version)) {
    refused(command, M6(process.version));
  }
  if (!isDirectory(projectPath)) {
    refused(command, `--project is not a directory: ${projectPath}`);
  }
  const session = ensureSession(command, projectPath);
  // The data directory is the install's to judge: a missing or unwritable
  // one only leaves the viewer missing, and the server starts all the
  // same (D2, 5.1 row 8; the spec: "if that fails the server still
  // starts"). An empty --data is `no data directory was given`.
  const outcome = ensureDeps({ appDir: APP_DIR, dataDir });
  if (outcome.depsDir) writeDepsLine(session, outcome.depsDir);
  const viewer = viewerFields(session, outcome);

  // A live record: one server already (5.2). The install above still ran,
  // so the remedy of M2 works on a running server too (test 16).
  const live = readRecord(session);
  if (live !== null && (await probe(live)) !== null) {
    done({
      command,
      ...viewer,
      status: 'already_running',
      message: messageFor(live.url, contentDir(session), true, viewer),
      url: live.url,
      pid: live.pid,
      project: projectPath,
      session_dir: session,
      screen_dir: contentDir(session),
      events_file: eventsFile(session),
    });
  }

  // Spawn detached, its output to the log; the parent may go first.
  const out = fs.openSync(logFile(session), 'a');
  const child = spawn(
    process.execPath,
    [path.join(APP_DIR, 'server.mjs'), '--session', session, '--project', projectPath],
    { detached: true, stdio: ['ignore', out, out] },
  );
  fs.closeSync(out);

  const ready = await waitForReady(session, child, READY_MS);
  if (ready === null) {
    const last = lastLines(logFile(session));
    try {
      child.kill('SIGTERM');
    } catch {
      // already gone
    }
    const detail = last || `the server did not become ready in ${READY_MS / 1000} s`;
    failed({
      command,
      message: `${detail} (the log: ${logFile(session)})`,
      project: projectPath,
      session_dir: session,
      screen_dir: contentDir(session),
      events_file: eventsFile(session),
    });
  }
  // One reconciliation tick: a start raced with another is settled by
  // whom the record names now (D4), so both calls answer with one address.
  let settled = ready.record;
  let iStarted = ready.started; // the record names this call's child
  await sleep(POLL_MS * 2);
  const latest = readRecord(session);
  if (latest !== null && latest.pid !== settled.pid && (await probe(latest)) !== null) {
    settled = latest;
    iStarted = latest.pid === child.pid;
  }
  done({
    command,
    ...viewer,
    status: iStarted ? 'started' : 'already_running',
    message: messageFor(settled.url, contentDir(session), !iStarted, viewer),
    url: settled.url,
    pid: settled.pid,
    project: projectPath,
    session_dir: session,
    screen_dir: contentDir(session),
    events_file: eventsFile(session),
  });
}

// The log's last word: the crash's Error line when the trace has one — any
// error class (`Error`, `TypeError`, `SyntaxError`, `Error [ERR_X]`), a
// Node banner (`Node.js v24`) names nothing — else the last line.
function lastLines(logPath) {
  try {
    const lines = fs.readFileSync(logPath, 'utf8').split('\n').filter((l) => l.trim() !== '');
    if (lines.length === 0) return '';
    const errorLine = lines.findLast((line) => /^[A-Za-z]*Error\b/.test(line));
    return (errorLine ?? lines[lines.length - 1]).slice(0, 400);
  } catch (error) {
    if (error.code === 'ENOENT') return ''; // no log yet
    throw error;
  }
}

async function doStop(command, projectPath) {
  if (!nodeOk(process.version)) {
    refused(command, M6(process.version));
  }
  if (!isDirectory(projectPath)) {
    refused(command, `--project is not a directory: ${projectPath}`);
  }
  baseOfStopped(command);
  const session = sessionDir(projectPath);
  const paths = {
    project: projectPath,
    session_dir: session,
    screen_dir: contentDir(session),
    events_file: eventsFile(session),
  };
  const record = readRecord(session);
  const live = record === null ? null : await probe(record);
  if (record === null || live === null) {
    done({
      command,
      status: 'not_running',
      message: M3(projectPath),
      ...paths,
    });
  }
  postStop(record);
  if (!(await waitPortClosed(record.port, STOP_MS))) {
    failed({
      command,
      message: M4(record.pid),
      url: record.url,
      pid: record.pid,
      ...paths,
    });
  }
  done({
    command,
    status: 'stopped',
    message: `Preview stopped for ${projectPath}.`,
    ...paths,
  });
}

async function doStatus(command, projectPath) {
  if (!nodeOk(process.version)) {
    refused(command, M6(process.version));
  }
  if (!isDirectory(projectPath)) {
    refused(command, `--project is not a directory: ${projectPath}`);
  }
  baseOfStopped(command);
  const session = sessionDir(projectPath);
  const paths = {
    project: projectPath,
    session_dir: session,
    screen_dir: contentDir(session),
    events_file: eventsFile(session),
  };
  const record = readRecord(session);
  const live = record === null ? null : await probe(record);
  if (record === null || live === null) {
    done({
      command,
      status: 'not_running',
      message: M3(projectPath),
      ...paths,
    });
  }
  done({
    command,
    status: 'running',
    message: M1(record.url, contentDir(session), true),
    url: record.url,
    pid: record.pid,
    ...paths,
  });
}

function postStop(record) {
  try {
    const request = http.request(
      {
        host: '127.0.0.1',
        port: record.port,
        path: '/__preview/stop',
        method: 'POST',
        headers: { 'X-Preview-Token': record.token, Host: `127.0.0.1:${record.port}` },
        timeout: 2000,
      },
      (response) => {
        response.resume();
      },
    );
    request.on('error', () => {
      // the port-close wait decides the outcome
    });
    request.end();
  } catch {
    // the port-close wait decides the outcome
  }
}

// ---- main -----------------------------------------------------------------------

const parsed = parseArguments(process.argv.slice(2));
if (parsed.error !== null) {
  usage(parsed.unknownVerb ? null : parsed.verb, parsed.error);
}
const command = parsed.verb;
const project = path.resolve(parsed.project ?? process.cwd());

// No catch-all here (3.2 "Errors"): every handled case names its codes; a
// fault no try handles ends the process with Node's trace and exit 1.
if (command === 'start') {
  await doStart(command, project, parsed.data);
} else if (command === 'stop') {
  await doStop(command, project);
} else {
  await doStatus(command, project);
}
