param(
    [Parameter(Mandatory=$true)][string]$Workspace,
    [string]$Stage = 'build/max71-desktop-test',
    [switch]$EnvOnly,
    [string]$Output = 'build/max71-desktop-delivery'
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $Workspace
if (!$EnvOnly -and ((Test-Path -LiteralPath $Stage) -or (Test-Path -LiteralPath $Output))) {
    throw 'Select fresh stage and delivery directories.'
}
$env:PYTHONDONTWRITEBYTECODE = '1'
$installer = 'build/issue116-installer-71'
New-Item -ItemType Directory -Force -Path $installer | Out-Null
$env:PYTHONPATH = ((@($PSScriptRoot,$installer,'build/max51-build-sources','build/max50-build-sources',
    'build/max49-build-sources','build/max48-build-sources','build/max47-build-sources','tools/issue81',
    'tools',(Join-Path $PSScriptRoot '../max68'),(Join-Path $PSScriptRoot '../max60'),'tools/python-libs','build/max44-review/deps') + @(43..36 | ForEach-Object {"build/max$_-build-sources"})) |
    ForEach-Object {(Resolve-Path -LiteralPath $_).Path}) -join ';'
if ($EnvOnly) { return }
function Invoke-DesktopBuildStep {
    python @args
    if ($LASTEXITCODE -ne 0) { throw "Failed MAX71 step $args" }
}
Invoke-DesktopBuildStep "$PSScriptRoot/build.py" build $Stage
Invoke-DesktopBuildStep "$PSScriptRoot/build.py" package $Stage
Invoke-DesktopBuildStep "$PSScriptRoot/test_desktop.py" $Stage
Invoke-DesktopBuildStep "$PSScriptRoot/regression.py" $Stage
Invoke-DesktopBuildStep 'build/max42-build-sources/verify_last_source.py' --stage $Stage
Invoke-DesktopBuildStep "$installer/verify_installer57_native.py" --stage $Stage
Invoke-DesktopBuildStep "$installer/verify_installer57.py" --stage $Stage
Invoke-DesktopBuildStep "$PSScriptRoot/test_max68.py" $Stage
Invoke-DesktopBuildStep "$PSScriptRoot/deliver.py" $Stage $Output
