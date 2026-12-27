# External Reviewer Setup

External CLIs (`claude`, `codex`, `agy`) are controlled by a single sentinel file: `~/.cold-review-auto` (`%USERPROFILE%\.cold-review-auto` on Windows). There is no environment variable and no shell startup file to edit.

## Enable or disable

Confirm with the user before creating or removing the sentinel file:

- **Enable on a personal machine**:
  - macOS / Linux: `touch ~/.cold-review-auto`
  - Windows PowerShell: `New-Item -Path "$env:USERPROFILE\.cold-review-auto" -ItemType File -Force`
- **Disable on a work machine**:
  - macOS / Linux: `rm -f ~/.cold-review-auto`
  - Windows PowerShell: `Remove-Item -Path "$env:USERPROFILE\.cold-review-auto" -ErrorAction SilentlyContinue`

When enabled, every installed supported CLI (`claude`, `codex`, `agy`) other than the host receives the review packet and can read local files beyond the workspace. Keep the file absent on machines whose content must stay with one provider.

## Smoke test

Each test sends only `Reply with the single word OK.` from a neutral temporary directory outside any git repository. Confirm `~/.cold-review-auto` exists first (otherwise the runner exits `0` without calling any CLI).

- **Same-tool reviewer**: start one fresh read-only subagent with `Reply with the single word OK.`
- **External CLIs (macOS / Linux)**:

  ```bash
  TMP_DIR="$(mktemp -d)"
  printf 'Reply with the single word OK.\n' | \
    python3 <skill-dir>/scripts/cold_review.py \
      --workspace "$TMP_DIR" --packet - --me none --timeout 2
  rm -rf "$TMP_DIR"
  ```

- **External CLIs (Windows PowerShell)**:

  ```powershell
  $tmp = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ("cr-" + [guid]::NewGuid().ToString("N").Substring(0,8)))
  "Reply with the single word OK." | python <skill-dir>\scripts\cold_review.py --workspace $tmp.FullName --packet - --me none --timeout 2
  Remove-Item -LiteralPath $tmp.FullName -Recurse -Force
  ```

Inspect each reviewer's section individually (exit code `0` means at least one succeeded, not that every CLI passed) and report one line per reviewer: label, passed/failed/missing, and any failure reason.
