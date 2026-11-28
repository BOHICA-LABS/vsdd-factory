// Session paths, the server record and the liveness probe
// (plan preview.md 3.3, D3, D4, 5.1 row 5).

import crypto from 'node:crypto';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';

import { PROBE_MS } from './rules.mjs';

// The temporary directory the way the hook runner's Python spells it:
// the first of TMPDIR, TEMP, TMP that names a directory, else /tmp,
// resolved. Node's own os.tmpdir() answers TMP before TEMP and checks no
// directory exists, which disagrees with Python's tempfile.gettempdir()
// when TEMP and TMP differ (plan section 4, D3); the session directory
// must fall in the runner's `tmp` class, so the orders must agree with it.
export function tempRoot(env = process.env) {
  for (const name of ['TMPDIR', 'TEMP', 'TMP']) {
    const value = env[name];
    if (value && isDirectory(value)) return fs.realpathSync(value);
  }
  return fs.realpathSync('/tmp');
}

// Is `value` a directory? Absent, or a path whose walk crosses a file
// (ENOTDIR), means no; anything else is a fault and ends the process
// (plan preview.md 3.2 "Errors").
export function isDirectory(value) {
  try {
    return fs.statSync(value).isDirectory();
  } catch (error) {
    if (error.code === 'ENOENT' || error.code === 'ENOTDIR') return false;
    throw error;
  }
}

// Is `candidate` a regular file? The same codes as isDirectory.
export function isFile(candidate) {
  try {
    return fs.statSync(candidate).isFile();
  } catch (error) {
    if (error.code === 'ENOENT' || error.code === 'ENOTDIR') return false;
    throw error;
  }
}

// The 16-hex key of a project: sha256 of the project's real path, so two
// spellings of one directory share a session.
export function sessionKey(projectPath) {
  const real = fs.realpathSync(path.resolve(projectPath));
  return crypto.createHash('sha256').update(real).digest('hex').slice(0, 16);
}

// The session directory and its contents. `base` is
// <tempRoot>/vsdd-preview-<uid>/, made 0700 by ensureDirs (D3).
export function baseDir(env = process.env) {
  return path.join(tempRoot(env), `vsdd-preview-${process.getuid()}`);
}

export function sessionDir(projectPath, env = process.env) {
  return path.join(baseDir(env), sessionKey(projectPath));
}

export function contentDir(sessionPath) {
  return path.join(sessionPath, 'content');
}

export function stateDir(sessionPath) {
  return path.join(sessionPath, 'state');
}

export function screenDir(sessionPath) {
  return contentDir(sessionPath);
}

export function eventsFile(sessionPath) {
  return path.join(stateDir(sessionPath), 'events.jsonl');
}

export function depsFile(sessionPath) {
  return path.join(stateDir(sessionPath), 'deps');
}

export function recordFile(sessionPath) {
  return path.join(stateDir(sessionPath), 'server.json');
}

export function logFile(sessionPath) {
  return path.join(stateDir(sessionPath), 'server.log');
}

// ---- the record ----------------------------------------------------------

// Read state/server.json and answer its fields, or null when absent,
// unreadable, or not of the record's shape (3.3): five fields, pid and
// port positive integers, token 32 hex, url a loopback http URL, project
// a string. A record of another shape is a stale record (5.1 row 5).
// Handled here, per row 5: absent (ENOENT), not a readable file at the
// path (ENOTDIR, EISDIR), unreadable (EACCES). Anything else is a fault.
export function readRecord(sessionPath) {
  let text;
  try {
    text = fs.readFileSync(recordFile(sessionPath), 'utf8');
  } catch (error) {
    if (['ENOENT', 'ENOTDIR', 'EISDIR', 'EACCES'].includes(error.code)) return null;
    throw error;
  }
  let value;
  try {
    value = JSON.parse(text);
  } catch {
    return null;
  }
  if (value === null || typeof value !== 'object' || Array.isArray(value)) return null;
  const { pid, port, token, url, project } = value;
  if (!Number.isInteger(pid) || pid <= 0) return null;
  if (!Number.isInteger(port) || port <= 0) return null;
  if (typeof token !== 'string' || !/^[0-9a-f]{32}$/.test(token)) return null;
  if (typeof url !== 'string' || !/^http:\/\/(127\.0\.0\.1|localhost):\d+$/.test(url)) return null;
  if (typeof project !== 'string' || project.length === 0) return null;
  return { pid, port, token, url, project };
}

// Replace the record whole (5.2): written as a dot-file beside it and
// renamed, mode 0600.
export function writeRecord(sessionPath, record) {
  const final = recordFile(sessionPath);
  const temporary = path.join(
    path.dirname(final),
    `.${path.basename(final)}.tmp-${process.pid}`,
  );
  fs.writeFileSync(temporary, `${JSON.stringify(record)}\n`, { mode: 0o600 });
  fs.renameSync(temporary, final);
}

// Remove the record when it still bears `token`; a record of another
// server is not ours to remove. Only its being gone already (ENOENT) is
// handled; anything else is a fault.
export function clearRecord(sessionPath, token) {
  const record = readRecord(sessionPath);
  if (record && record.token === token) {
    try {
      fs.unlinkSync(recordFile(sessionPath));
    } catch (error) {
      if (error.code !== 'ENOENT') throw error;
    }
  }
}

// ---- the probe -----------------------------------------------------------

// Is the server of `record` answering? A GET of /__preview/identity with
// the record's token is answered 200 {"pid": n} within PROBE_MS; anything
// else — no answer, a refusal, a wrong pid — says not live (5.1 row 5).
// The answer is the record's pid when live, else null.
export async function probe(record) {
  if (!record) return null;
  const answer = await new Promise((resolve) => {
    let settled = false;
    const timer = setTimeout(() => done(null), PROBE_MS);
    const done = (value) => {
      if (!settled) {
        settled = true;
        clearTimeout(timer);
        resolve(value);
      }
    };
    const request = http.request(
      {
        host: '127.0.0.1',
        port: record.port,
        path: '/__preview/identity',
        method: 'GET',
        headers: { 'X-Preview-Token': record.token, Host: `127.0.0.1:${record.port}` },
        timeout: PROBE_MS,
      },
      (response) => {
        let body = '';
        response.on('data', (chunk) => {
          body += chunk;
          if (body.length > 4096) request.destroy();
        });
        response.on('end', () => {
          if (response.statusCode !== 200) return done(null);
          try {
            const parsed = JSON.parse(body);
            if (
              parsed &&
              Number.isInteger(parsed.pid) &&
              parsed.pid === record.pid
            ) {
              done(record.pid);
              return;
            }
          } catch {
            // falls through to null
          }
          done(null);
        });
        response.on('error', () => done(null));
      },
    );
    request.on('timeout', () => {
      request.destroy();
      done(null);
    });
    request.on('error', () => done(null));
    request.end();
  });
  return answer;
}
