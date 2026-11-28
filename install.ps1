$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$skillDst = Join-Path $env:USERPROFILE ".gemini\config\skills\review"
$ruleDstDir = Join-Path $env:USERPROFILE ".gemini\config\rules"

New-Item -ItemType Directory -Force -Path (Split-Path -Parent $skillDst), $ruleDstDir | Out-Null
if (Test-Path $skillDst) { Remove-Item -Path $skillDst -Recurse -Force }
Copy-Item -Path (Join-Path $root "skills\review") -Destination $skillDst -Recurse -Force
Copy-Item -Path (Join-Path $root "rules\review-shortcut.md") -Destination (Join-Path $ruleDstDir "review-shortcut.md") -Force

Write-Host "Installed QuorumScribe (review skill) to:"
Write-Host "  Skill: $skillDst"
Write-Host "  Rule : $(Join-Path $ruleDstDir 'review-shortcut.md')"
Write-Host "Start a new Antigravity conversation and say '评审：...' or '轻量评审：...' to trigger."
