#!/usr/bin/env python3
"""Render instructions/ and registry.json into dist/ for the install scripts.

Usage: python3 scripts/build.py [--out DIR]

dist/ is committed. The install scripts read only the TSV files and rendered
files in it, so they need no JSON or YAML parser.
"""

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANAGED_NOTE = "<!-- Managed by skills-registry-frankie. Local edits are overwritten on the next install. -->"
COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)


class BuildError(Exception):
    pass


def strip_comments(text):
    return re.sub(r"\n{3,}", "\n\n", COMMENT_RE.sub("", text)).strip()


def parse_rule(path):
    """Parse a rule file: a frontmatter block with description and globs, then a body."""
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n?(.*)", text, re.DOTALL)
    if not match:
        raise BuildError(f"{path}: missing frontmatter")
    meta = {}
    for line in match.group(1).splitlines():
        if not line.strip():
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise BuildError(f"{path}: invalid frontmatter line: {line!r}")
        meta[key.strip()] = value.strip()
    unknown = set(meta) - {"description", "globs"}
    if unknown:
        raise BuildError(f"{path}: unknown frontmatter keys: {sorted(unknown)}")
    description = meta.get("description", "")
    if not description:
        raise BuildError(f"{path}: description is required")
    try:
        globs = json.loads(meta.get("globs", ""))
    except json.JSONDecodeError as error:
        raise BuildError(f"{path}: globs must be a JSON array of strings") from error
    if not isinstance(globs, list) or not globs or not all(isinstance(g, str) and g.strip() for g in globs):
        raise BuildError(f"{path}: globs must be a non-empty JSON array of strings")
    if any("," in g for g in globs):
        raise BuildError(f"{path}: globs must not contain commas")
    return {"name": path.stem, "description": description, "globs": globs, "body": strip_comments(match.group(2))}


def quote(value):
    return json.dumps(value, ensure_ascii=False)


def render_rule(rule, fmt):
    body = rule["body"]
    if fmt == "claude":
        paths = "".join(f"  - {quote(g)}\n" for g in rule["globs"])
        front = f"---\npaths:\n{paths}---\n"
    elif fmt == "copilot":
        front = f"---\ndescription: {quote(rule['description'])}\napplyTo: {quote(','.join(rule['globs']))}\n---\n"
    elif fmt == "antigravity":
        front = (
            f"---\ntrigger: glob\ndescription: {quote(rule['description'])}\n"
            f"globs: {quote(', '.join(rule['globs']))}\n---\n"
        )
    elif fmt == "plain":
        front = f"# {rule['description']}\n\nApplies to: {', '.join(rule['globs'])}\n"
    else:
        raise BuildError(f"unknown rule format: {fmt}")
    return f"{front}{MANAGED_NOTE}\n\n{body}\n"


def pointer_section(rules, target):
    base = target["base"]
    if base.get("env"):
        location = f"`${base['env']}`, or `~/{base['default']}` when it is unset"
    else:
        location = f"`~/{base['default']}`"
    lines = [
        "## File-type rules",
        "",
        f"Before creating or editing files that match a pattern below, read the rule file. Paths are relative to {location}.",
        "",
    ]
    for rule in rules:
        patterns = ", ".join(f"`{g}`" for g in rule["globs"])
        lines.append(f"- {patterns}: `{target['rules']['dir']}/{rule['name']}{target['rules']['fileSuffix']}`")
    return "\n".join(lines)


def location(target, rel):
    """Resolve a target-relative path into manifest columns: env, base, relpath."""
    if rel.startswith("~/"):
        return "-", ".", rel[2:]
    base = target["base"]
    return base.get("env") or "-", base["default"], rel


def build(out):
    targets = json.loads((ROOT / "targets.json").read_text(encoding="utf-8"))["targets"]
    registry = json.loads((ROOT / "registry.json").read_text(encoding="utf-8"))["skills"]

    global_body = strip_comments((ROOT / "instructions" / "global.md").read_text(encoding="utf-8"))
    rules = [parse_rule(p) for p in sorted((ROOT / "instructions" / "rules").glob("*.md"))]
    rules = [r for r in rules if r["body"]]

    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    manifest = []
    target_rows = []
    for target_id, target in targets.items():
        target_rows.append(f"{target_id}\t{target['name']}")
        tdir = out / target_id
        rules_cfg = target["rules"]

        # Skills directory: filled at install time from skills.tsv.
        keep = ",".join(target.get("skillsKeep") or []) or "-"
        manifest.append((target_id, "skills", "-", *location(target, target["skillsDir"]), keep))

        # Rules directory.
        rules_src = "-"
        if rules:
            rules_dir = tdir / "rules"
            rules_dir.mkdir(parents=True)
            fmt = rules_cfg["format"] if rules_cfg["mode"] == "native" else "plain"
            for rule in rules:
                (rules_dir / f"{rule['name']}{rules_cfg['fileSuffix']}").write_text(render_rule(rule, fmt), encoding="utf-8")
            rules_src = f"dist/{target_id}/rules"
        manifest.append((target_id, "dir", rules_src, *location(target, rules_cfg["dir"]), "-"))

        # Always-on instructions file.
        parts = [global_body] if global_body else []
        if rules and rules_cfg["mode"] == "pointer":
            parts.append(pointer_section(rules, target))
        instr_src = "-"
        if parts:
            tdir.mkdir(parents=True, exist_ok=True)
            name = target["instructionsFile"]
            (tdir / name).write_text(MANAGED_NOTE + "\n\n" + "\n\n".join(parts) + "\n", encoding="utf-8")
            instr_src = f"dist/{target_id}/{name}"
        manifest.append((target_id, "file", instr_src, *location(target, target["instructionsFile"]), "-"))

    skill_rows = []
    for skill in registry:
        src = skill["source"]
        if src["type"] == "local":
            skill_rows.append(f"{skill['name']}\tlocal\t{src['path']}\t-\t-")
        else:
            repo = src["repository"].removeprefix("https://github.com/")
            skill_rows.append(f"{skill['name']}\tgithub\t{src['path']}\t{repo}\t{src['commit']}")

    header = "# Generated by scripts/build.py. Do not edit.\n"
    (out / "targets.tsv").write_text(header + "\n".join(target_rows) + "\n", encoding="utf-8")
    (out / "skills.tsv").write_text(header + "\n".join(skill_rows) + "\n", encoding="utf-8")
    (out / "manifest.tsv").write_text(header + "\n".join("\t".join(row) for row in manifest) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "dist", help="output directory (default: dist/)")
    args = parser.parse_args()
    try:
        build(args.out)
    except BuildError as error:
        print(f"build failed: {error}", file=sys.stderr)
        return 1
    print(f"Built {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
