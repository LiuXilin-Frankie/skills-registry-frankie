#!/usr/bin/env python3
"""Validate the repository: layout, registry, targets, instructions, and dist/ freshness.

Usage: python3 scripts/check.py
"""

import filecmp
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402

TOP_LEVEL = {
    ".gitattributes", ".gitignore", "AGENTS.md", "LICENSE", "README.md", "dist", "docs", "install",
    "instructions", "registry.json", "scripts", "skill_maps.md", "skills", "targets.json",
}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")

errors = []


def fail(message):
    errors.append(message)


def skill_frontmatter_name(skill_md):
    match = re.match(r"---\n(.*?)\n---", skill_md.read_text(encoding="utf-8"), re.DOTALL)
    if not match:
        return None
    for line in match.group(1).splitlines():
        if line.startswith("name:"):
            return line.partition(":")[2].strip().strip("\"'")
    return None


def check_layout():
    actual = {p.name for p in ROOT.iterdir() if p.name != ".git"}
    if actual != TOP_LEVEL:
        fail(f"top-level entries differ: missing {sorted(TOP_LEVEL - actual)}, unexpected {sorted(actual - TOP_LEVEL)}")
    for name in ("install.sh", "install.ps1"):
        if not (ROOT / "install" / name).is_file():
            fail(f"install/{name} is missing")


def check_registry():
    data = json.loads((ROOT / "registry.json").read_text(encoding="utf-8"))
    if data.get("schemaVersion") != 2 or not DATE_RE.match(data.get("updatedAt", "")):
        fail("registry.json: schemaVersion must be 2 and updatedAt a date")
    names = set()
    local_paths = set()
    for skill in data.get("skills", []):
        name = skill.get("name", "")
        where = f"registry.json: {name or '<unnamed>'}"
        if not NAME_RE.match(name):
            fail(f"{where}: name must be kebab-case")
        if name in names:
            fail(f"{where}: duplicate name")
        names.add(name)
        if not skill.get("description"):
            fail(f"{where}: description is required")
        lic = skill.get("license") or {}
        if not lic.get("spdx") or not str(lic.get("url", "")).startswith("https://"):
            fail(f"{where}: license.spdx and license.url are required")
        src = skill.get("source") or {}
        if src.get("type") == "local":
            if src.get("path") != f"skills/{name}":
                fail(f"{where}: local path must be skills/{name}")
            skill_md = ROOT / "skills" / name / "SKILL.md"
            if not skill_md.is_file():
                fail(f"{where}: {skill_md.relative_to(ROOT)} is missing")
            elif skill_frontmatter_name(skill_md) != name:
                fail(f"{where}: SKILL.md frontmatter name does not match")
            local_paths.add(name)
        elif src.get("type") == "github":
            if not re.match(r"^https://github\.com/[\w.-]+/[\w.-]+$", src.get("repository", "")):
                fail(f"{where}: repository must be https://github.com/<owner>/<repo>")
            path = src.get("path", "")
            if not path or path.startswith("/") or ".." in path.split("/"):
                fail(f"{where}: path must be a relative path inside the repository")
            if not SHA_RE.match(src.get("commit", "")):
                fail(f"{where}: commit must be a full 40-character SHA")
            if not DATE_RE.match(skill.get("verifiedAt", "")):
                fail(f"{where}: verifiedAt must be a date")
        else:
            fail(f"{where}: source.type must be local or github")
    for skill in data.get("skills", []):
        for dep in skill.get("requires", []):
            if dep not in names:
                fail(f"registry.json: {skill['name']} requires unknown skill {dep}")
    on_disk = {p.name for p in (ROOT / "skills").iterdir() if p.is_dir()}
    if on_disk != local_paths:
        fail(f"skills/ directories and local registry entries differ: {sorted(on_disk ^ local_paths)}")
    catalog = (ROOT / "docs" / "skills.md").read_text(encoding="utf-8")
    for name in names:
        if f"`{name}`" not in catalog:
            fail(f"docs/skills.md does not list `{name}`")


def check_skill_map():
    text = (ROOT / "skill_maps.md").read_text(encoding="utf-8")
    head, sep, body = text.partition("\n### ")
    listed = re.findall(r"(?m)^(\d+)\. (.+)$", head)
    sections = re.findall(r"(?m)^### (\d+)\. (.+)$", sep + body)
    if listed != sections:
        fail("skill_maps.md: the task list and the section headings differ")
    if re.search(r"(?m)^\d+\. ", sep + body):
        fail("skill_maps.md: numbered task-list lines appear below the task list")


def check_targets():
    data = json.loads((ROOT / "targets.json").read_text(encoding="utf-8"))
    for target_id, target in data.get("targets", {}).items():
        where = f"targets.json: {target_id}"
        for key in ("name", "base", "skillsDir", "instructionsFile", "rules"):
            if key not in target:
                fail(f"{where}: {key} is required")
        rules = target.get("rules", {})
        if rules.get("mode") not in ("native", "pointer"):
            fail(f"{where}: rules.mode must be native or pointer")
        if rules.get("mode") == "native" and rules.get("format") not in ("claude", "copilot", "antigravity"):
            fail(f"{where}: native rules need a known format")
        for key in ("dir", "fileSuffix"):
            if not rules.get(key):
                fail(f"{where}: rules.{key} is required")


def check_instructions_and_dist():
    try:
        for path in sorted((ROOT / "instructions" / "rules").glob("*.md")):
            build.parse_rule(path)
        with tempfile.TemporaryDirectory() as tmp:
            fresh = Path(tmp) / "dist"
            build.build(fresh)
            compare(fresh, ROOT / "dist")
    except build.BuildError as error:
        fail(f"instructions: {error}")


def compare(fresh, committed):
    if not committed.is_dir():
        fail("dist/ is missing; run python3 scripts/build.py")
        return
    diff = filecmp.dircmp(fresh, committed)
    stale = []

    def walk(d, prefix=""):
        stale.extend(prefix + n for n in d.left_only + d.right_only + d.diff_files + d.funny_files)
        for name, sub in d.subdirs.items():
            walk(sub, f"{prefix}{name}/")

    walk(diff)
    if stale:
        fail(f"dist/ is out of date ({', '.join(sorted(stale))}); run python3 scripts/build.py")


def check_install_scripts():
    result = subprocess.run(["bash", "-n", str(ROOT / "install" / "install.sh")], capture_output=True, text=True)
    if result.returncode != 0:
        fail(f"install/install.sh has syntax errors: {result.stderr.strip()}")


def main():
    check_layout()
    check_registry()
    check_targets()
    check_skill_map()
    check_instructions_and_dist()
    if (ROOT / "install" / "install.sh").is_file():
        check_install_scripts()
    if errors:
        print("Check failed:", file=sys.stderr)
        for message in errors:
            print(f"- {message}", file=sys.stderr)
        return 1
    print("All checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
