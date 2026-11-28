$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$skillDst = Join-Path $env:USERPROFILE ".gemini\config\skills\review"
$ruleDstDir = Join-Path $env:USERPROFILE ".gemini\config\rules"
$localCfg = Join-Path $skillDst "config\engines.local.json"
$runner = Join-Path $skillDst "scripts\run_cli_agent.py"

Write-Host "AgyCouncil installer" -ForegroundColor Cyan
Write-Host "===================="

# 1) Preserve an existing engines.local.json so upgrades never wipe user keys.
$backup = $null
if (Test-Path $localCfg) {
    $backup = Join-Path $env:TEMP ("agycouncil-engines-{0}.json" -f (Get-Date -Format "yyyyMMddHHmmss"))
    Copy-Item -Path $localCfg -Destination $backup -Force
    Write-Host "Detected existing engine config, backed up to: $backup"
}

New-Item -ItemType Directory -Force -Path (Split-Path -Parent $skillDst), $ruleDstDir | Out-Null
if (Test-Path $skillDst) { Remove-Item -Path $skillDst -Recurse -Force }
Copy-Item -Path (Join-Path $root "skills\review") -Destination $skillDst -Recurse -Force
Copy-Item -Path (Join-Path $root "rules\review-shortcut.md") -Destination (Join-Path $ruleDstDir "review-shortcut.md") -Force

# 2) Restore the backup, or seed the template on a fresh install.
$configDir = Split-Path -Parent $localCfg
New-Item -ItemType Directory -Force -Path $configDir | Out-Null
if ($backup -and (Test-Path $backup)) {
    Copy-Item -Path $backup -Destination $localCfg -Force
    Remove-Item -Path $backup -Force
    Write-Host "Engine config preserved: $localCfg" -ForegroundColor Green
} else {
    $example = Join-Path $skillDst "config\engines.example.json"
    if (Test-Path $example) {
        Copy-Item -Path $example -Destination $localCfg -Force
        Write-Host "Engine config template created: $localCfg" -ForegroundColor Green
    }
}

Write-Host ""
Write-Host "Installed to:"
Write-Host "  Skill : $skillDst"
Write-Host "  Rule  : $(Join-Path $ruleDstDir 'review-shortcut.md')"
Write-Host "  Config: $localCfg"
Write-Host ""
Write-Host "NEXT (required): finish the three-engine setup" -ForegroundColor Yellow
Write-Host "  1) Self-check:"
Write-Host "     python `"$runner`" --doctor"
Write-Host "  2) For every engine reported as not ready, either sign in with that CLI,"
Write-Host "     or fill base_url + api_key + model in:"
Write-Host "     $localCfg"
Write-Host "  3) Re-test (sends one tiny request per engine):"
Write-Host "     python `"$runner`" --doctor --probe"
Write-Host ""
Write-Host "Then start a new Antigravity conversation and say '评审：...' or '轻量评审：...'."
