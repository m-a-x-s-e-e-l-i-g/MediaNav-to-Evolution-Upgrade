param(
    [Parameter(Mandatory=$true)][string]$Workspace,
    [string]$Stage = 'build/max59-clock-test',
    [string]$Output = 'build/max59-clock-delivery',
    [ValidateSet(59,62)][int]$Revision = 59
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $Workspace
if ($Revision -eq 62) {
    if (!$PSBoundParameters.ContainsKey('Stage')) { $Stage = 'build/max62-clock-test' }
    if (!$PSBoundParameters.ContainsKey('Output')) { $Output = 'build/max62-clock-delivery' }
}
if ((Test-Path -LiteralPath $Stage) -or (Test-Path -LiteralPath $Output)) {
    throw 'Select fresh stage and delivery directories.'
}
$env:PYTHONDONTWRITEBYTECODE = '1'
$installer = "build/issue80-installer$Revision"
New-Item -ItemType Directory -Force -Path $installer | Out-Null
$env:PYTHONPATH = ((@($PSScriptRoot,"$PSScriptRoot/../max62",$installer,'build/max51-build-sources','build/max50-build-sources',
    'build/max49-build-sources','build/max48-build-sources','build/max47-build-sources','tools/issue81',
    'tools','tools/python-libs','build/max44-review/deps') + @(43..36 | ForEach-Object {"build/max$_-build-sources"})) |
    ForEach-Object {(Resolve-Path -LiteralPath $_).Path}) -join ';'
function Invoke-ClockBuildStep {
    python @args
    if ($LASTEXITCODE -ne 0) { throw "Failed MAX$Revision step $args" }
}
Invoke-ClockBuildStep -c "import sys; sys.exit(0 if __debug__ else 'Build requires Python assertions')"
Invoke-ClockBuildStep "$PSScriptRoot/build.py" build $Stage --revision $Revision
Invoke-ClockBuildStep "$PSScriptRoot/build.py" package $Stage --revision $Revision
Invoke-ClockBuildStep "$PSScriptRoot/test_diag.py" $Stage
Invoke-ClockBuildStep "$PSScriptRoot/../max58/test_clock.py" $Stage
Invoke-ClockBuildStep 'build/max42-build-sources/verify_last_source.py' --stage $Stage
Invoke-ClockBuildStep "$installer/verify_installer57_native.py" --stage $Stage
Invoke-ClockBuildStep "$installer/verify_installer57.py" --stage $Stage
if ($Revision -eq 62) {
    Invoke-ClockBuildStep "$PSScriptRoot/../max62/test_profile.py" $Stage
}
Invoke-ClockBuildStep "$PSScriptRoot/deliver.py" $Stage $Output --revision $Revision
