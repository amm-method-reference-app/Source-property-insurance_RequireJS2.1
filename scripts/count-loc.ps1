# Reproducible line counts. "code lines" = non-blank lines that are not comment-only.
# Comment-only rules: Python/PowerShell '#', SQL '--', JavaScript/TSS '//' and lines inside /* ... */ blocks, XML '<!-- ... -->'.
# Groups: Client application (web/*.html, js, css) / Backend (shared PINS Python backend, unchanged) /
#         Tests (browser test + backend tests) / QA tooling / SQL / Scripts / Project files (none).
# The scale figure: application + tests code lines, where application = client + backend.
param([switch]$Inventory)
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
function Measure-File([string]$path, [string]$kind) {
    $lines = [IO.File]::ReadAllLines($path); $code = 0; $inBlock = $false
    foreach ($l in $lines) {
        $t = $l.Trim(); if ($t -eq '') { continue }
        if ($inBlock) { if ($t -match '(\*/|-->)$') { $inBlock = $false }; continue }
        $skip = $false
        if ($kind -eq 'hash' -and $t.StartsWith('#')) { $skip = $true }
        elseif ($kind -eq 'sql' -and $t.StartsWith('--')) { $skip = $true }
        elseif ($kind -eq 'slash') {
            if ($t.StartsWith('//')) { $skip = $true }
            elseif ($t.StartsWith('/*')) { $skip = $true; if ($t -notmatch '\*/$') { $inBlock = $true } }
        }
        elseif ($kind -eq 'xml' -and $t.StartsWith('<!--')) { $skip = $true; if ($t -notmatch '-->$') { $inBlock = $true } }
        if (-not $skip) { $code++ }
    }
    [pscustomobject]@{ Physical = $lines.Count; Code = $code }
}
function Kind-Of($file, $kind) {
    if ($kind -ne 'mixed') { return $kind }
    switch ($file.Extension) { '.py' { 'hash' } '.js' { 'slash' } '.tss' { 'slash' } '.html' { 'xml' } '.css' { 'slash' } '.json' { 'none' } '.jshintrc' { 'none' } '.bowerrc' { 'none' } default { 'slash' } }
}
$groups = @(
    @{ Name = 'Client application (JavaScript, HTML, CSS; vendored libraries excluded)'; Files = @(Get-ChildItem "$root\web" -Recurse -File | Where-Object { $_.FullName -notmatch '\\lib\\' -and $_.Extension -in '.js','.html','.css' }); Kind = 'mixed' },
    @{ Name = 'Backend application (Python, shared)'; Files = @(Get-ChildItem "$root\backend" -Recurse -Filter *.py); Kind = 'hash' },
    @{ Name = 'Tests (browser test + backend Python tests)'; Files = @(Get-ChildItem "$root\tests" -Recurse -Include *.js,*.py); Kind = 'mixed' },
    @{ Name = 'QA tooling (Python)'; Files = @(Get-ChildItem "$root\tools" -Recurse -Filter *.py); Kind = 'mixed' },
    @{ Name = 'SQL schema'; Files = @(Get-ChildItem "$root\db" -Filter *.sql); Kind = 'sql' },
    @{ Name = 'Scripts (PowerShell)'; Files = @(Get-ChildItem "$root\scripts" -Filter *.ps1); Kind = 'hash' },
    @{ Name = 'Project files (build configuration)'; Files = @(Get-Item "$root\build.js","$root\package.json","$root\.jshintrc"); Kind = 'mixed' }
)
$rows = @(); $detail = @()
foreach ($g in $groups) {
    $p = 0; $c = 0
    foreach ($f in $g.Files) { $m = Measure-File $f.FullName (Kind-Of $f $g.Kind); $p += $m.Physical; $c += $m.Code; $detail += [pscustomobject]@{ Group = $g.Name; File = $f.FullName.Substring($root.Length + 1); Physical = $m.Physical; Code = $m.Code } }
    $rows += [pscustomobject]@{ Group = $g.Name; Files = @($g.Files).Count; Physical = $p; Code = $c }
}
$rows | Format-Table -AutoSize
$client = ($rows | Where-Object { $_.Group -like 'Client*' }).Code
$backend = ($rows | Where-Object { $_.Group -like 'Backend*' }).Code
$tests = ($rows | Where-Object { $_.Group -like 'Tests*' }).Code
Write-Host ("Application + tests code lines (the scale figure): {0}  (client {1}, backend {2}, tests {3})" -f ($client + $backend + $tests), $client, $backend, $tests)
Write-Host ("Client code lines alone: {0}   (the part written for this edition)" -f $client)
if ($Inventory) { $detail | Sort-Object Group, File | Format-Table -AutoSize | Out-String -Width 220 | Write-Host }
