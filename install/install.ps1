<#
.SYNOPSIS
Install this harness archive into user-level agent configuration (Windows).

.DESCRIPTION
The archive fully owns the locations listed in dist/manifest.tsv for each selected
tool: entries that are not in the archive are removed. Dot entries and the names in
the keep column are never touched. Every change is previewed, needs confirmation,
and is backed up first. Unselected tools are left untouched.

If this script fails, do not finish the installation by hand. Fix the script and
run it again.

.EXAMPLE
powershell -ExecutionPolicy Bypass -File install\install.ps1
powershell -ExecutionPolicy Bypass -File install\install.ps1 -Tools claude-code,codex -DryRun
#>
[CmdletBinding()]
param(
    [string[]]$Tools = @(),
    [switch]$DryRun
)

Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'

function Fail([string]$Message) {
    [Console]::Error.WriteLine("error: $Message")
    exit 1
}

function Write-ColdReviewNote {
    # Report the extra reviewers of the cold-review skill; changes nothing.
    Write-Host ''
    if ($env:COLD_REVIEW_CLI) {
        Write-Host "Cold review: COLD_REVIEW_CLI=$($env:COLD_REVIEW_CLI)"
    } else {
        Write-Host 'Cold review: COLD_REVIEW_CLI is not set in this shell.'
    }
    if ($env:PLAN_REVIEW_CLI) {
        Write-Host "Cold review: PLAN_REVIEW_CLI=$($env:PLAN_REVIEW_CLI) is no longer read; it was renamed to COLD_REVIEW_CLI."
    }
    Write-Host 'To set, change, or test the reviewers, ask your agent: "Use cold-review to check my reviewer setup."'
}

function Read-Tsv([string]$Path) {
    $rows = New-Object System.Collections.Generic.List[object]
    foreach ($line in [IO.File]::ReadAllLines($Path)) {
        if ($line -and -not $line.StartsWith('#')) { $rows.Add($line.Split("`t")) }
    }
    return ,$rows
}

function Test-Exists([string]$Path) {
    return $null -ne (Get-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue)
}

function Join-Rel([string]$Base, [string]$Rel) {
    if (-not $Rel) { return $Base }
    return Join-Path $Base ($Rel -replace '/', [IO.Path]::DirectorySeparatorChar)
}

$RepoDir = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$Dist = Join-Path $RepoDir 'dist'
foreach ($f in 'targets.tsv', 'skills.tsv', 'manifest.tsv') {
    if (-not (Test-Path -LiteralPath (Join-Path $Dist $f))) {
        Fail "dist/$f is missing; run python3 scripts/build.py on the maintainer machine"
    }
}
$UserHome = if ($env:USERPROFILE) { $env:USERPROFILE } else { $HOME }
if (-not $UserHome) { Fail 'cannot determine the home directory' }
if (-not (Get-Command tar -ErrorAction SilentlyContinue)) { Fail 'tar is required (included in Windows 10 1803 and later)' }

# --- Select tools -------------------------------------------------------------

$targets = Read-Tsv (Join-Path $Dist 'targets.tsv')
$targetIds = @($targets | ForEach-Object { $_[0] })

$selection = @($Tools | ForEach-Object { $_.Split(',') } | Where-Object { $_ })
if ($selection.Count -eq 0) {
    Write-Host 'Which tools should this archive manage on this machine?'
    for ($i = 0; $i -lt $targets.Count; $i++) {
        Write-Host ("  {0}) {1} - {2}" -f ($i + 1), $targets[$i][0], $targets[$i][1])
    }
    $answer = Read-Host 'Enter numbers or ids separated by commas, or "all"'
    $selection = @($answer.Split(',') | ForEach-Object { $_.Trim() } | Where-Object { $_ })
}

$selected = New-Object System.Collections.Generic.List[string]
if ($selection.Count -eq 1 -and $selection[0] -eq 'all') {
    foreach ($id in $targetIds) { $selected.Add($id) }
} else {
    foreach ($item in $selection) {
        $id = $null
        if ($item -match '^\d+$') {
            $n = [int]$item
            if ($n -ge 1 -and $n -le $targetIds.Count) { $id = $targetIds[$n - 1] }
        } elseif ($targetIds -contains $item) {
            $id = $item
        }
        if (-not $id) { Fail "unknown tool: $item" }
        if (-not $selected.Contains($id)) { $selected.Add($id) }
    }
}
if ($selected.Count -eq 0) { Fail 'no tools selected' }

# --- Stage skills ---------------------------------------------------------------

$work = Join-Path ([IO.Path]::GetTempPath()) ('skills-registry-frankie-' + [guid]::NewGuid().ToString('N'))
$stage = Join-Path $work 'skills'
New-Item -ItemType Directory -Path $stage, (Join-Path $work 'downloads'), (Join-Path $work 'extract') | Out-Null

try {
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    } catch { }

    Write-Host 'Staging skills...'
    foreach ($row in (Read-Tsv (Join-Path $Dist 'skills.tsv'))) {
        $name, $kind, $spath, $repo, $commit = $row
        $dest = Join-Path $stage $name
        if ($kind -eq 'local') {
            Copy-Item -LiteralPath (Join-Rel $RepoDir $spath) -Destination $dest -Recurse
        } else {
            $key = ($repo -replace '/', '__') + '-' + $commit
            $archive = Join-Path $work "downloads\$key.tar.gz"
            if (-not (Test-Path -LiteralPath $archive)) {
                $ProgressPreference = 'SilentlyContinue'
                try {
                    Invoke-WebRequest -Uri "https://codeload.github.com/$repo/tar.gz/$commit" -OutFile $archive -UseBasicParsing
                } catch {
                    Fail "download failed: $repo@$commit ($($_.Exception.Message))"
                }
            }
            $top = ($repo.Split('/')[1]) + '-' + $commit
            $extract = Join-Path $work "extract\$key"
            New-Item -ItemType Directory -Path $extract -Force | Out-Null
            & tar -xzf $archive -C $extract "$top/$spath" 2>$null
            if ($LASTEXITCODE -ne 0) { Fail "$spath not found in $repo@$commit" }
            Copy-Item -LiteralPath (Join-Rel (Join-Path $extract $top) $spath) -Destination $dest -Recurse
        }
        if (-not (Test-Path -LiteralPath (Join-Path $dest 'SKILL.md'))) { Fail "staged skill $name has no SKILL.md" }
    }

    # --- Plan -------------------------------------------------------------------

    $plan = New-Object System.Collections.Generic.List[object]

    function Resolve-Target([string]$EnvName, [string]$Default, [string]$Rel) {
        $base = $null
        if ($EnvName -ne '-') { $base = [Environment]::GetEnvironmentVariable($EnvName) }
        if (-not $base) {
            if ($Default -eq '.') { $base = $UserHome } else { $base = Join-Rel $UserHome $Default }
        }
        return Join-Rel $base $Rel
    }

    function Add-Step([string]$Action, [string]$Tool, [string]$Src, [string]$Dest) {
        $plan.Add([pscustomobject]@{ Action = $Action; Tool = $Tool; Src = $Src; Dest = $Dest })
    }

    function Add-Write([string]$Tool, [string]$Src, [string]$Dest) {
        if (Test-Exists $Dest) { Add-Step 'replace' $Tool $Src $Dest } else { Add-Step 'add' $Tool $Src $Dest }
    }

    function Add-Mirror([string]$Tool, [string]$Src, [string]$Dest, [string]$Keep) {
        $keepNames = @()
        if ($Keep -ne '-') { $keepNames = $Keep.Split(',') }
        if (Test-Path -LiteralPath $Dest -PathType Container) {
            foreach ($entry in (Get-ChildItem -LiteralPath $Dest -Force)) {
                if ($entry.Name.StartsWith('.') -or $keepNames -contains $entry.Name) { continue }
                if ($Src -eq '-' -or -not (Test-Exists (Join-Path $Src $entry.Name))) {
                    Add-Step 'remove' $Tool '-' $entry.FullName
                }
            }
        }
        if ($Src -ne '-') {
            foreach ($entry in (Get-ChildItem -LiteralPath $Src -Force)) {
                if ($entry.Name.StartsWith('.')) { continue }
                Add-Write $Tool $entry.FullName (Join-Path $Dest $entry.Name)
            }
        }
    }

    foreach ($row in (Read-Tsv (Join-Path $Dist 'manifest.tsv'))) {
        $tool, $kind, $src, $envName, $default, $rel, $keep = $row
        if (-not $selected.Contains($tool)) { continue }
        $dest = Resolve-Target $envName $default $rel
        switch ($kind) {
            'skills' { Add-Mirror $tool $stage $dest $keep }
            'dir' {
                if ($src -ne '-') { $src = Join-Rel $RepoDir $src }
                Add-Mirror $tool $src $dest $keep
            }
            'file' {
                if ($src -eq '-') {
                    if (Test-Exists $dest) { Add-Step 'remove' $tool '-' $dest }
                } else {
                    Add-Write $tool (Join-Rel $RepoDir $src) $dest
                }
            }
        }
    }

    # --- Preview ----------------------------------------------------------------

    Write-Host ''
    Write-Host 'Planned changes (add / replace / remove):'
    foreach ($tool in $selected) {
        Write-Host "[$tool]"
        $steps = @($plan | Where-Object { $_.Tool -eq $tool })
        if ($steps.Count -eq 0) { Write-Host '  (nothing to change)' }
        foreach ($step in $steps) { Write-Host ('  {0,-8} {1}' -f $step.Action, $step.Dest) }
    }

    if ($selected.Contains('codex')) {
        $override = Join-Path (Resolve-Target 'CODEX_HOME' '.codex' '') 'AGENTS.override.md'
        if (Test-Exists $override) {
            Write-Host ''
            Write-Host "warning: $override exists; Codex reads it instead of AGENTS.md."
        }
    }

    $unselected = @($targetIds | Where-Object { -not $selected.Contains($_) })
    if ($unselected.Count -gt 0) {
        Write-Host ''
        Write-Host ('Not selected, left untouched (may still hold content from an earlier install): ' + ($unselected -join ' '))
    }

    if ($plan.Count -eq 0) {
        Write-Host ''
        Write-Host 'Nothing to change.'
        Write-ColdReviewNote
        exit 0
    }
    if ($DryRun) {
        Write-Host ''
        Write-Host 'Dry run: no changes made.'
        Write-ColdReviewNote
        exit 0
    }

    Write-Host ''
    $confirm = Read-Host 'Apply these changes? Existing items are backed up first. [y/N]'
    if ($confirm -notmatch '^(y|yes)$') {
        Write-Host 'Cancelled: no changes made.'
        Write-ColdReviewNote
        exit 0
    }

    # --- Apply ------------------------------------------------------------------

    $backup = Join-Path $UserHome ('.skills-registry-frankie-backups\' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
    $backedUp = $false
    foreach ($step in $plan) {
        if ($step.Action -ne 'add') {
            $item = Get-Item -LiteralPath $step.Dest -Force
            $relative = $step.Dest -replace '^[A-Za-z]:', '' -replace '^[\\/]+', ''
            $saved = Join-Path $backup $relative
            New-Item -ItemType Directory -Path (Split-Path $saved -Parent) -Force | Out-Null
            if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
                $linkTarget = ''
                if ($item.PSObject.Properties['Target'] -and $item.Target) { $linkTarget = [string]($item.Target | Select-Object -First 1) }
                [IO.File]::WriteAllText($saved + '.symlink.txt', "Symbolic link to: $linkTarget")
                if ($item.PSIsContainer) { [IO.Directory]::Delete($step.Dest) } else { [IO.File]::Delete($step.Dest) }
            } else {
                Copy-Item -LiteralPath $step.Dest -Destination $saved -Recurse
                Remove-Item -LiteralPath $step.Dest -Recurse -Force
            }
            $backedUp = $true
        }
        if ($step.Action -ne 'remove') {
            New-Item -ItemType Directory -Path (Split-Path $step.Dest -Parent) -Force | Out-Null
            Copy-Item -LiteralPath $step.Src -Destination $step.Dest -Recurse
        }
    }

    Write-Host ''
    Write-Host "Done: $($plan.Count) change(s) applied."
    if ($backedUp) { Write-Host "Backup: $backup" }
    Write-ColdReviewNote
} finally {
    if (Test-Path -LiteralPath $work) { Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue }
}
