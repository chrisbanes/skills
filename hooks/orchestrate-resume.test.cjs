const assert = require('node:assert/strict');
const { execFileSync, spawnSync } = require('node:child_process');
const { createHash } = require('node:crypto');
const { mkdirSync, mkdtempSync, realpathSync, rmSync, writeFileSync } = require('node:fs');
const { tmpdir } = require('node:os');
const { dirname, join } = require('node:path');
const { test } = require('node:test');
const config = require('./hooks.json');

const [sessionStart] = config.hooks.SessionStart;
const [handler] = sessionStart.hooks;

test('the plugin hooks only resume and compaction', () => {
  assert.deepEqual(Object.keys(config.hooks), ['SessionStart']);
  assert.equal(sessionStart.matcher, 'compact|resume');
});

function fixture(t) {
  const home = mkdtempSync(join(tmpdir(), 'orchestrate-hook-'));
  t.after(() => rmSync(home, { recursive: true, force: true }));
  const repo = join(home, 'repo');
  const env = { ...process.env, HOME: home, USERPROFILE: home, GIT_CONFIG_NOSYSTEM: '1', GIT_CONFIG_GLOBAL: join(home, 'empty-config') };
  mkdirSync(repo);
  function git(...args) {
    return execFileSync('git', ['-c', 'user.name=Hook Test', '-c', 'user.email=test@example.com', ...args], { cwd: repo, env, stdio: 'pipe' });
  }
  git('init', '-b', 'main');
  git('commit', '--allow-empty', '-m', 'Base');
  function run(input, extraEnv = {}) {
    const result = spawnSync(handler.command, {
      shell: true,
      cwd: home,
      env: { ...env, CLAUDE_PLUGIN_ROOT: dirname(__dirname), ...extraEnv },
      input,
      encoding: 'utf8',
      timeout: 2_000,
    });
    assert.ifError(result.error);
    assert.equal(result.status, 0);
    assert.equal(result.stderr, '');
    return result.stdout;
  }
  function ledger(path) {
    mkdirSync(dirname(path), { recursive: true });
    writeFileSync(path, '{}');
  }
  return { home, repo, git, run, ledger };
}

test('looks up the remote default ledger from a subdirectory and stays quiet if it is absent', (t) => {
  const { home, repo, git, run, ledger } = fixture(t);
  git('remote', 'add', 'origin', 'git@example.com:owner/project.git');
  git('update-ref', 'refs/remotes/origin/main', 'HEAD');
  git('symbolic-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/main');
  const cwd = join(repo, 'subdirectory');
  mkdirSync(cwd);
  const input = JSON.stringify({ source: 'compact', cwd });
  assert.equal(run(input), '');
  ledger(join(home, '.local/state/orchestrate/example.com/owner/project/tasks.json'));
  const output = run(input);
  assert.match(output, /reread the orchestrate skill.*Rebuild and Authority.*rebuild before any mutation/);
  assert.match(output, /If you are a task lead.*reread the lead-task skill.*Rebuild and Authority.*task state file.*rebuild before any mutation/);
  assert.equal(run(JSON.stringify({ source: 'startup', cwd })), '');
});

test('reads the committed override instead of the current branch or default ledger', (t) => {
  const { home, repo, git, run, ledger } = fixture(t);
  git('remote', 'add', 'origin', 'https://example.com/owner/project.git');
  const facts = join(repo, 'docs/agents/orchestrate.md');
  mkdirSync(dirname(facts), { recursive: true });
  writeFileSync(facts, '| Ledger | `~/chosen ledger.json`, outside project checkouts |\n');
  git('add', '.');
  git('commit', '-m', 'Set ledger');
  git('update-ref', 'refs/remotes/origin/main', 'HEAD');
  git('symbolic-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/main');
  git('switch', '-c', 'topic');
  writeFileSync(facts, '| Ledger | `~/different.json` |\n');
  git('commit', '-am', 'Override on topic only');
  ledger(join(home, 'different.json'));
  ledger(join(home, '.local/state/orchestrate/example.com/owner/project/tasks.json'));
  const cwd = join(repo, 'docs');
  const input = JSON.stringify({ source: 'resume', cwd });
  assert.equal(run(input), '');
  ledger(join(home, 'chosen ledger.json'));
  assert.match(run(input), /treat this as a wake/);
  git('update-ref', '-d', 'refs/remotes/origin/main');
  assert.equal(run(input), '');
});

test('uses the Git common directory for a local worktree and suppresses input and Git errors', (t) => {
  const { home, repo, git, run, ledger } = fixture(t);
  const worktree = join(home, 'worktree');
  git('worktree', 'add', '-b', 'topic', worktree);
  const key = createHash('sha256').update(realpathSync(join(repo, '.git'))).digest('hex');
  ledger(join(home, '.local/state/orchestrate/local', key, 'tasks.json'));
  assert.match(run(JSON.stringify({ source: 'resume', cwd: worktree })), /treat this as a wake/);
  assert.equal(run(JSON.stringify({ source: 'resume', cwd: home })), '');
  assert.equal(run('{bad json'), '');
  assert.equal(run('{}', { CLAUDE_PLUGIN_ROOT: home }), '');
});
