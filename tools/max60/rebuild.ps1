param(
    [Parameter(Mandatory=$true)][string]$Workspace,
    [string]$Stage = 'build/max60-reconnect-test',
    [switch]$EnvOnly,
    [string]$Output = 'build/max60-reconnect-delivery'
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $Workspace
if (!$EnvOnly -and ((Test-Path -LiteralPath $Stage) -or (Test-Path -LiteralPath $Output))) {
    throw 'Select fresh stage and delivery directories.'
}
$env:PYTHONDONTWRITEBYTECODE = '1'
$installer = 'build/issue85-installer'
New-Item -ItemType Directory -Force -Path $installer | Out-Null
$env:PYTHONPATH = ((@($PSScriptRoot,$installer,'build/max51-build-sources','build/max50-build-sources',
    'build/max49-build-sources','build/max48-build-sources','build/max47-build-sources','tools/issue81',
    'tools','tools/python-libs','build/max44-review/deps') + @(43..36 | ForEach-Object {"build/max$_-build-sources"})) |
    ForEach-Object {(Resolve-Path -LiteralPath $_).Path}) -join ';'
if ($EnvOnly) { return }
function Invoke-ReconnectBuildStep {
    python @args
    if ($LASTEXITCODE -ne 0) { throw "Failed MAX60 step $args" }
}
Invoke-ReconnectBuildStep "$PSScriptRoot/build.py" build $Stage
Invoke-ReconnectBuildStep "$PSScriptRoot/build.py" package $Stage
Invoke-ReconnectBuildStep "$PSScriptRoot/test_reconnect.py" $Stage
Invoke-ReconnectBuildStep 'build/max42-build-sources/verify_last_source.py' --stage $Stage
Invoke-ReconnectBuildStep "$installer/verify_installer57_native.py" --stage $Stage
Invoke-ReconnectBuildStep "$installer/verify_installer57.py" --stage $Stage
Invoke-ReconnectBuildStep "$PSScriptRoot/test_max30.py" $Stage
Invoke-ReconnectBuildStep "$PSScriptRoot/deliver.py" $Stage $Output
