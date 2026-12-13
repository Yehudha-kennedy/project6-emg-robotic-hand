param([string]$Stage="all", [string]$Archive="")
$ErrorActionPreference="Stop"
$env:PYTHONUTF8="1"
$root=Split-Path -Parent $PSScriptRoot
$python=Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) { $python=(Get-Command python.exe).Source }
$cli=@((Join-Path $PSScriptRoot 'reproduce_r4.py'),$Stage)
if ($Archive) { $cli+=@('--archive',(Resolve-Path -LiteralPath $Archive).Path) }
& $python @cli
if ($LASTEXITCODE -ne 0) { throw "R4 stage $Stage failed with exit code $LASTEXITCODE" }
