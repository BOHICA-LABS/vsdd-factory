// Dependency install (plan preview.md D2, 5.1 rows 8 and 9, 5.3): the
// browser packages are installed by `npm ci` into the plugin's data
// directory, once per lock, and a failure never stops HTML preview.

import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';

import { INSTALL_MS } from './rules.mjs';
import { isFile, isDirectory } from './paths.mjs';

const MARKER = '.vsdd-preview-stage';
const ENTRY_FILES = [
  'node_modules/@excalidraw/excalidraw/dist/excalidraw.production.min.js',
  'node_modules/react/umd/react.production.min.js',
  'node_modules/react-dom/umd/react-dom.production.min.js',
];

const STAGE_RE = /^stage-(\d+)-([0-9a-f]{8})$/;

// Install the packages for `appDir`'s lock under `dataDir`, or answer why
// not. The answer is { depsDir } on success — the directory holding
// node_modules — or { reason } on failure, with `reason` one of the
// sentences of message M2. Every failure leaves a server able to start.
//
// One rule for the data directory's faults (WR-preview-C1-2): an error
// whose path lies under `dataDir`, carrying a file-system code, becomes
// the closed reason `the data directory cannot be written (<code>)` —
// after the call removes its own stage — and the server still starts. A
// fault from anywhere else is not the data directory's and keeps the
// trace. `code` answers the code when the rule holds, else null.
export function dataDirFault(error, dataDir) {
  if (error === null || typeof error !== 'object') return null;
  if (typeof error.code !== 'string' || typeof error.path !== 'string') return null;
  const underHere = error.path === dataDir || error.path.startsWith(`${dataDir}${path.sep}`);
  return underHere ? error.code : null;
}

export function ensureDeps({ appDir, dataDir, limitMs = INSTALL_MS }) {
  if (!dataDir) {
    return { reason: 'no data directory was given' };
  }
  if (!path.isAbsolute(dataDir)) {
    return { reason: 'the data directory is not an absolute path' };
  }

  // One spelling of the data directory for the whole call: the paths built
  // under it are normalized, so the fault rule must compare against the
  // resolved form and never against --data as typed, where a trailing
  // slash or a dot would split the rule in two (widen-preview-r3-C1-1).
  const resolved = path.resolve(dataDir);

  let stage = null;
  try {
    return ensureDepsIntoDataDir({
      appDir,
      dataDir: resolved,
      limitMs,
      claimStage: (made) => {
        stage = made;
      },
    });
  } catch (error) {
    // The removal of the call's own stage is part of the handler
    // (WR-preview-C1-2): a fault of it under the data directory goes on
    // to the closed reason, carrying the first fault's code when that
    // too was the data directory's; anything else keeps the trace.
    let removalFault = null;
    if (stage !== null) {
      try {
        fs.rmSync(stage, { recursive: true, force: true });
      } catch (removalError) {
        removalFault = dataDirFault(removalError, resolved);
        if (removalFault === null) throw removalError;
      }
    }
    const code = dataDirFault(error, resolved) ?? removalFault;
    if (code !== null) {
      return { reason: `the data directory cannot be written (${code})` };
    }
    throw error;
  }
}

function ensureDepsIntoDataDir({ appDir, dataDir, limitMs, claimStage }) {
  // The data directory may not exist yet: the platform hands the session
  // its path and no one has made it. The preview creates it and writes its
  // files there itself.
  try {
    fs.mkdirSync(path.join(dataDir, 'preview'), { recursive: true });
  } catch (error) {
    return { reason: `the data directory cannot be written (${error.code ?? 'unknown'})` };
  }

  const lockPath = path.join(appDir, 'package-lock.json');
  const packageJsonPath = path.join(appDir, 'package.json');
  let lockText;
  try {
    lockText = fs.readFileSync(lockPath, 'utf8');
    fs.accessSync(packageJsonPath, fs.constants.R_OK);
  } catch (error) {
    return { reason: `npm failed: the app's package files are unreadable (${error.code ?? 'unknown'})` };
  }

  const hash = crypto.createHash('sha256').update(lockText).digest('hex').slice(0, 16);
  const target = path.join(dataDir, 'preview', `deps-${hash}`);

  if (hasEntryFiles(target)) {
    return { depsDir: target };
  }

  // A target directory that is there without its entry files would never
  // repair itself: every start would rerun npm and lose the rename to it.
  // Nothing is removed for the person — the reason says what to remove.
  //
  // The entry files are asked once more first (ORCH-1642): the rename is
  // atomic, so a target another start placed whole between the two
  // questions stands whole here and this start takes it (row 9) instead of
  // naming it for removal. The reason stays for a directory that still
  // lacks an entry file at this second asking.
  if (isDirectory(target)) {
    if (hasEntryFiles(target)) {
      return { depsDir: target };
    }
    return { reason: `${target} is incomplete; remove it` };
  }

  pruneDeadStages(path.join(dataDir, 'preview'));

  const stage = path.join(
    dataDir,
    'preview',
    `stage-${process.pid}-${crypto.randomBytes(4).toString('hex')}`,
  );
  claimStage(stage);
  try {
    fs.mkdirSync(stage); // a plain mkdir: the stage is this call's own (5.3)
    fs.writeFileSync(path.join(stage, MARKER), `${process.pid}\n`);
    fs.copyFileSync(packageJsonPath, path.join(stage, 'package.json'));
    fs.copyFileSync(lockPath, path.join(stage, 'package-lock.json'));
  } catch (error) {
    removeOwnStage(stage);
    return { reason: `the data directory cannot be written (${error.code ?? 'unknown'})` };
  }

  const npm = findNpm();
  if (npm === null) {
    removeOwnStage(stage);
    return { reason: 'npm is not on PATH' };
  }

  const failure = runNpm(npm, stage, limitMs);
  if (failure !== null) {
    removeOwnStage(stage);
    return { reason: failure };
  }

  const missing = ENTRY_FILES.find((entry) => !isFile(path.join(stage, entry)));
  if (missing !== undefined) {
    removeOwnStage(stage);
    return { reason: `${missing} is missing after the install` };
  }

  try {
    fs.renameSync(stage, target);
  } catch (error) {
    if (error.code !== 'ENOTEMPTY' && error.code !== 'EEXIST') {
      removeOwnStage(stage);
      // A fault of the rename under the data directory is the data
      // directory's, not npm's (widen-preview-r3-C2-3): the closed reason
      // carries its code. The fault's path is the rename's source — this
      // call's own stage, under the resolved data directory — so every
      // coded rename fault takes the closed reason; anything else is not
      // the data directory's and keeps the trace (fix-preview-C1-1).
      const dataFault = dataDirFault(error, dataDir);
      if (dataFault !== null) {
        return { reason: `the data directory cannot be written (${dataFault})` };
      }
      throw error;
    }
    // Another install of the same lock won the rename: the target is this
    // target. Discard only our own stage (5.3) and take the winner's.
    removeOwnStage(stage);
    if (hasEntryFiles(target)) {
      return { depsDir: target };
    }
    return { reason: `${target} is incomplete; remove it` };
  }
  return { depsDir: target };
}

function hasEntryFiles(dir) {
  return ENTRY_FILES.every((entry) => isFile(path.join(dir, entry)));
}

// Our own stage, made by this process and kept in a variable: removable
// without further proof (5.3).
function removeOwnStage(stage) {
  fs.rmSync(stage, { recursive: true, force: true });
}

// Look for `npm` along PATH: a file named npm in a PATH directory. Node
// and npm may live apart; the test's PATH holds what the case needs. A
// directory this call cannot search (EACCES) or one crossed by a file
// (ENOTDIR) holds no npm it can see and is skipped; anything else is a
// fault (WR-preview-C1-2).
export function findNpm(env = process.env) {
  const dirs = (env.PATH ?? '').split(path.delimiter).filter(Boolean);
  for (const dir of dirs) {
    let found = null;
    try {
      const candidate = path.join(dir, 'npm');
      if (fs.statSync(candidate).isFile()) found = candidate;
    } catch (error) {
      if (!['ENOENT', 'ENOTDIR', 'EACCES'].includes(error.code)) throw error;
    }
    if (found !== null) return found;
  }
  return null;
}

function runNpm(npm, stage, limitMs) {
  const result = spawnSync(
    npm,
    ['ci', '--omit=dev', '--ignore-scripts', '--no-audit', '--no-fund', '--fetch-retries=0'],
    {
      cwd: stage,
      stdio: ['ignore', 'pipe', 'pipe'],
      timeout: limitMs,
      killSignal: 'SIGTERM',
      maxBuffer: 4 * 1024 * 1024,
    },
  );
  if (result.signal !== null && result.status === null) {
    // The sentence of M2, derived from the limit: whole seconds when the
    // limit is whole seconds, the milliseconds otherwise.
    return limitMs % 1000 === 0
      ? `npm did not finish in ${limitMs / 1000} seconds`
      : `npm did not finish in ${limitMs} ms`;
  }
  if (result.error) {
    return `npm failed: ${(`${result.error.message}`.split('\n')[0] ?? '').slice(0, 200)}`;
  }
  if (result.status !== 0) {
    const combined = `${result.stdout ?? ''}${result.stderr ?? ''}`.trim();
    const lastLine = (combined.split('\n').pop() ?? '').slice(0, 200);
    return `npm failed: ${lastLine || `exit ${result.status}`}`;
  }
  return null;
}

// Remove the stages a killed call left behind (5.3): a directory directly
// in `previewDir`, named stage-<pid>-<hex>, holding a regular marker file
// bearing that same pid, whose process is gone. The proofs that fail leave
// it untouched: no marker, a live pid, a symlink, a marker whose pid is
// not the name's own (WR-preview-C1-4).
export function pruneDeadStages(previewDir) {
  let entries;
  try {
    entries = fs.readdirSync(previewDir);
  } catch (error) {
    if (error.code === 'ENOENT') return; // no preview directory: nothing to prune
    throw error;
  }
  for (const name of entries) {
    const nameMatch = STAGE_RE.exec(name);
    if (nameMatch === null) continue;
    const stage = path.join(previewDir, name);
    let info;
    try {
      info = fs.lstatSync(stage);
    } catch (error) {
      if (error.code === 'ENOENT') continue; // gone already
      throw error;
    }
    if (!info.isDirectory()) continue;
    let markerText;
    try {
      const marker = fs.lstatSync(path.join(stage, MARKER));
      if (!marker.isFile()) continue;
      markerText = fs.readFileSync(path.join(stage, MARKER), 'utf8');
    } catch (error) {
      if (error.code !== 'ENOENT') throw error;
      continue; // no marker: untouched
    }
    const markerPid = Number.parseInt(markerText.trim(), 10);
    if (!Number.isInteger(markerPid)) continue;
    // 5.3's proof is a marker bearing the name's own pid: a stage named
    // for one pid that holds another's marker is not ours to judge.
    if (Number.parseInt(nameMatch[1], 10) !== markerPid) continue;
    try {
      process.kill(markerPid, 0); // a live pid owns its stage
      continue;
    } catch (error) {
      if (error.code === 'EPERM' || error.code === 'EINVAL') continue;
      if (error.code !== 'ESRCH') throw error;
    }
    fs.rmSync(stage, { recursive: true, force: true });
  }
}
