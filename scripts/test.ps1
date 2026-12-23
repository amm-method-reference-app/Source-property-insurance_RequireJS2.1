# Runs every check that can run on a PC with Python 3 (no Node.js, npm or RequireJS2.1 tool is needed or used):
#   1. contract + configuration check of the source against the live backend (+ -Mutate proves the checker can fail)
#   2. the backend's own Python tests (unchanged copy of the PINS backend)
#   3. with -Browser <path to msedge.exe or chrome.exe> [-Shots <dir>]: the app driven in a headless browser against a live backend.
#      The build step is a PYTHON EMULATION (tools/qa/emulate_build.py), not the real tool: see docs/STATUS.md.
param([switch]$Mutate, [string]$Browser = '', [string]$Shots = '')
$ErrorActionPreference = 'Stop'
$env:PYTHONDONTWRITEBYTECODE = '1'
$root = Join-Path $PSScriptRoot '..'
$m = @(); if ($Mutate) { $m = @('--mutate') }
& python -W ignore -I (Join-Path $root 'tools\qa\contract-check.py') @m; if ($LASTEXITCODE) { throw 'contract check failed' }
Push-Location (Join-Path $root 'tests\py'); try { & python -W ignore -I -m unittest discover -s . -p 'test_*.py'; if ($LASTEXITCODE) { throw 'backend python tests failed' } } finally { Pop-Location }
if ($Browser -ne '') {
    $a = @($Browser); if ($Shots -ne '') { $a += $Shots }
    & python -W ignore -I (Join-Path $root 'tests\js\browser_test.py') @a; if ($LASTEXITCODE) { throw 'browser test failed' }
} else { Write-Host 'Browser test skipped: pass -Browser "C:\Path\to\msedge.exe" to run it.' }
Write-Host 'Reminder: the real RequireJS2.1 tool was never run. See docs/STATUS.md.'