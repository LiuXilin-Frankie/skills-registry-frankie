#!/usr/bin/env node
import { cp, lstat, mkdir, readFile, rm } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const manifest = JSON.parse(await readFile(join(root, 'package.json'), 'utf8'));
const help = `training-curve-plot ${manifest.version}

Usage:
  training-curve-plot install [--dir <skills-directory>]
  training-curve-plot --help
  training-curve-plot --version

Default: .agents/skills/training-curve-plot in the current project.
For Claude Code: install --dir .claude/skills
The skill name is appended to --dir. Existing destinations are never replaced.
Python dependencies are installed separately; see the installed INSTALL.md.`;

async function main(args) {
  if (!args.length || (args.length === 1 && ['--help', '-h'].includes(args[0]))) {
    console.log(help);
    return;
  }
  if (args.length === 1 && args[0] === '--version') {
    console.log(manifest.version);
    return;
  }
  if (args[0] !== 'install' || !(args.length === 1 ||
      (args.length === 3 && args[1] === '--dir' && args[2].trim() && !args[2].startsWith('-')))) {
    throw new Error('Invalid arguments. Run training-curve-plot --help.');
  }
  const target = resolve(args[2] ?? '.agents/skills', 'training-curve-plot');
  try {
    await lstat(target);
    throw new Error(`Destination already exists: ${target}. Move it aside before reinstalling.`);
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
  }
  await mkdir(dirname(target), { recursive: true });
  // Exclusive creation also refuses dangling symlinks and concurrent installs.
  await mkdir(target);
  try {
    const files = [
      'SKILL.md', 'agents/openai.yaml', 'scripts/curve_style.py', 'scripts/plot_example.py',
      'examples/demo.json', 'references/input-format.md', 'INSTALL.md', 'LICENSE',
      'requirements.txt', 'requirements-lock-py312.txt', 'DEPENDENCIES.json',
    ];
    for (const file of files) {
      await mkdir(dirname(join(target, file)), { recursive: true });
      await cp(join(root, file), join(target, file), { errorOnExist: true, force: false });
    }
  } catch (error) {
    await rm(target, { recursive: true, force: true });
    throw error;
  }
  console.log(`Installed training-curve-plot ${manifest.version} to ${target}`);
  console.log(`Next: follow ${join(target, 'INSTALL.md')} to prepare Python and render the example.`);
}

main(process.argv.slice(2)).catch(error => {
  console.error(`training-curve-plot: ${error.message}`);
  process.exitCode = 1;
});
