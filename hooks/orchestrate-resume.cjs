const { execFileSync } = require('node:child_process');
const { createHash } = require('node:crypto');
const { readFileSync, realpathSync, statSync } = require('node:fs');
const { homedir } = require('node:os');
const { isAbsolute, join } = require('node:path');

const factsPath = 'docs/agents/orchestrate.md';
const reminder = 'If you are this repository’s orchestrate lead, treat this as a wake: reread the orchestrate skill, its runtime Rebuild and Authority instructions, docs/agents/orchestrate.md and the ledger, then rebuild before any mutation. If you are a task lead for this repository, reread the lead-task skill, the bound runtime’s Rebuild and Authority instructions and your task state file, then rebuild before any mutation; you are not the lead.';

function git(cwd, ...args) {
  return execFileSync('git', args, {
    cwd,
    encoding: 'utf8',
    env: { ...process.env, GIT_ALLOW_PROTOCOL: '', GIT_NO_LAZY_FETCH: '1' },
    stdio: ['ignore', 'pipe', 'ignore'],
    timeout: 400,
    maxBuffer: 64 * 1024,
  }).trim();
}

function repository(cwd) {
  const remotes = git(cwd, 'remote').split('\n').filter(Boolean);
  if (remotes.length) {
    const remote = remotes.includes('origin') ? 'origin' : remotes.length === 1 && remotes[0];
    if (!remote) return;
    const ref = git(cwd, 'symbolic-ref', `refs/remotes/${remote}/HEAD`);
    const url = git(cwd, 'remote', 'get-url', '--', remote);
    const scp = url.match(/^(?:[^@/:]+@)?([^/:]+):([^/].*)$/);
    const parsed = new URL(scp ? `ssh://${scp[1]}/${scp[2]}` : url);
    const parts = parsed.pathname.replace(/^\//, '').replace(/\/$/, '').replace(/\.git$/, '').split('/');
    if (!parsed.hostname || parts.length < 2 || parts.some((part) => !/^(?!\.{1,2}$)[\w.-]+$/.test(part))) return;
    return { ref, key: join(parsed.hostname, ...parts) };
  }

  const branches = git(cwd, 'for-each-ref', '--format=%(refname)', 'refs/heads').split('\n').filter(Boolean);
  const defaults = branches.filter((ref) => ['refs/heads/main', 'refs/heads/master'].includes(ref));
  const ref = branches.length === 1 ? branches[0] : defaults.length === 1 && defaults[0];
  if (!ref) return;
  const commonDir = realpathSync(git(cwd, 'rev-parse', '--path-format=absolute', '--git-common-dir'));
  return { ref, key: join('local', createHash('sha256').update(commonDir).digest('hex')) };
}

function ledgerPath(cwd, { ref, key }) {
  const entry = git(cwd, 'ls-tree', '--full-tree', ref, '--', factsPath);
  if (entry) {
    if (!/^100(?:644|755) blob /.test(entry)) return;
    const facts = git(cwd, 'show', `${ref}:${factsPath}`);
    const rows = facts.split('\n').filter((line) => /^\s*\|\s*Ledger\s*\|/i.test(line));
    if (rows.length) {
      if (rows.length !== 1) return;
      const value = rows[0].match(/^\s*\|\s*Ledger\s*\|\s*`([^`|]+)`(?:\s*,[^|]*)?\s*\|\s*$/i)?.[1];
      if (value?.startsWith('~/')) return join(homedir(), value.slice(2));
      if (value && isAbsolute(value)) return value;
      return;
    }
  }
  return join(homedir(), '.local', 'state', 'orchestrate', key, 'tasks.json');
}

try {
  const { cwd, source } = JSON.parse(readFileSync(0, 'utf8'));
  if (['compact', 'resume'].includes(source) && typeof cwd === 'string' && isAbsolute(cwd)) {
    const repo = repository(cwd);
    const ledger = repo && ledgerPath(cwd, repo);
    if (ledger && statSync(ledger).isFile()) process.stdout.write(`${reminder}\n`);
  }
} catch {
  // A reminder is optional when the session, repository or ledger cannot be read.
}
