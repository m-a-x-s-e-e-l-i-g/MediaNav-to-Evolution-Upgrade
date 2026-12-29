param(
    [Parameter(Mandatory=$true)][string]$Workspace,
    [string]$Stage = 'build/max68-handsfree-test',
    [switch]$EnvOnly,
    [string]$Output = 'build/max68-handsfree-delivery'
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $Workspace
if (!$EnvOnly -and ((Test-Path -LiteralPath $Stage) -or (Test-Path -LiteralPath $Output))) {
    throw 'Select fresh stage and delivery directories.'
}
$env:PYTHONDONTWRITEBYTECODE = '1'
$installer = 'build/issue86-installer'
New-Item -ItemType Directory -Force -Path $installer | Out-Null
$env:PYTHONPATH = ((@($PSScriptRoot,$installer,'build/max51-build-sources','build/max50-build-sources',
    'build/max49-build-sources','build/max48-build-sources','build/max47-build-sources','tools/issue81',
    'tools',(Join-Path $PSScriptRoot '../max60'),'tools/python-libs','build/max44-review/deps') + @(43..36 | ForEach-Object {"build/max$_-build-sources"})) |
    ForEach-Object {(Resolve-Path -LiteralPath $_).Path}) -join ';'
if ($EnvOnly) { return }
function Invoke-HandsFreeBuildStep {
    python @args
    if ($LASTEXITCODE -ne 0) { throw "Failed MAX68 step $args" }
}
Invoke-HandsFreeBuildStep "$PSScriptRoot/build.py" build $Stage
Invoke-HandsFreeBuildStep "$PSScriptRoot/build.py" package $Stage
Invoke-HandsFreeBuildStep "$PSScriptRoot/test_handsfree.py" $Stage
Invoke-HandsFreeBuildStep "$PSScriptRoot/test_reconnect.py" $Stage
Invoke-HandsFreeBuildStep 'build/max42-build-sources/verify_last_source.py' --stage $Stage
Invoke-HandsFreeBuildStep "$installer/verify_installer57_native.py" --stage $Stage
Invoke-HandsFreeBuildStep "$installer/verify_installer57.py" --stage $Stage
Invoke-HandsFreeBuildStep "$PSScriptRoot/test_max60.py" $Stage
Invoke-HandsFreeBuildStep "$PSScriptRoot/deliver.py" $Stage $Output
