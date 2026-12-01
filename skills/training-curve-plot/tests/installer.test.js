import { after, before, test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, mkdirSync, readFileSync, writeFileSync, existsSync, rmSync, symlinkSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const temp = mkdtempSync(join(tmpdir(), 'training-curve-test-'));
const project = join(temp, 'project with spaces');
let cli;
const run = (args, cwd = project) => spawnSync(process.execPath, [cli, ...args], { cwd, encoding: 'utf8' });
function npm(args, cwd) {
  assert.ok(process.env.npm_execpath, 'Run these tests with npm test');
  const result = spawnSync(process.execPath, [process.env.npm_execpath, ...args], { cwd, encoding: 'utf8' });
  assert.equal(result.status, 0, result.stderr || result.stdout);
  return result;
}

before(() => {
  mkdirSync(project);
  const packed = JSON.parse(npm(['pack', '--ignore-scripts', '--json', '--pack-destination', temp], root).stdout)[0];
  const contents = packed.files.map(file => file.path);
  for (const path of ['SKILL.md', 'LICENSE', 'README.md', 'bin/cli.js', 'scripts/plot_example.py', 'references/input-format.md', 'requirements-lock-py312.txt']) {
    assert.ok(contents.includes(path), `Missing packed resource: ${path}`);
  }
  assert.ok(!contents.some(path => /(^|\/)(tests|node_modules|\.venv|__pycache__|\.git)(\/|$)|\.tgz$/.test(path)));
  writeFileSync(join(project, 'package.json'), '{"private":true}');
  npm(['install', '--ignore-scripts', '--no-audit', '--no-fund', join(temp, packed.filename)], project);
  cli = join(project, 'node_modules/training-curve-plot/bin/cli.js');
});
after(() => rmSync(temp, { recursive: true, force: true }));

test('packed npm executable installs all runtime resources in the default directory', () => {
  const result = npm(['exec', '--offline', '--', 'training-curve-plot', 'install'], project);
  assert.match(result.stdout, /Installed training-curve-plot/);
  const target = join(project, '.agents/skills/training-curve-plot');
  for (const path of ['SKILL.md', 'scripts/curve_style.py', 'scripts/plot_example.py', 'examples/demo.json', 'agents/openai.yaml', 'INSTALL.md', 'LICENSE', 'requirements.txt', 'requirements-lock-py312.txt', 'DEPENDENCIES.json', 'references/input-format.md']) {
    assert.equal(readFileSync(join(target, path), 'utf8'), readFileSync(join(root, path), 'utf8'));
  }
});

test('custom destination accepts spaces and preserves existing edits on reinstall', () => {
  const destination = join(temp, 'custom skills');
  assert.equal(run(['install', '--dir', destination]).status, 0);
  const skill = join(destination, 'training-curve-plot/SKILL.md');
  writeFileSync(skill, 'local edits');
  assert.equal(run(['install', '--dir', destination]).status, 1);
  assert.equal(readFileSync(skill, 'utf8'), 'local edits');
});

test('invalid arguments cause no installation', () => {
  const fresh = join(temp, 'invalid');
  mkdirSync(fresh);
  for (const args of [['install', '--dir'], ['install', '--wat'], ['install', '--dir', ''], ['unknown']]) {
    assert.equal(run(args, fresh).status, 1);
  }
  assert.ok(!existsSync(join(fresh, '.agents')));
});

test('help and version work without Python or installation', () => {
  assert.match(run(['--help']).stdout, /Usage:/);
  assert.equal(run(['--version']).stdout.trim(), JSON.parse(readFileSync(join(root, 'package.json'), 'utf8')).version);
});

test('an existing symlink is not overwritten', { skip: process.platform === 'win32' }, () => {
  const base = join(temp, 'symlink-test');
  mkdirSync(base);
  symlinkSync(join(temp, 'absent'), join(base, 'training-curve-plot'));
  assert.equal(run(['install', '--dir', base]).status, 1);
  assert.ok(!existsSync(join(temp, 'absent')));
});
