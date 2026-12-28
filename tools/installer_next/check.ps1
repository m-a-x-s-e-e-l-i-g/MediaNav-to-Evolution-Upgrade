param([Parameter(Mandatory=$true)][string]$Workspace,
      [Parameter(Mandatory=$true)][string]$Stage,
      [switch]$Release61, [switch]$Release63, [switch]$Release64, [switch]$Release65,
      [string]$PriorDelivery, [string]$Output)
$ErrorActionPreference = 'Stop'
if ($Stage -notmatch '^[a-zA-Z0-9_-]+$') { throw 'Use a fresh build directory name' }
if (([int]$Release61 + [int]$Release63 + [int]$Release64 + [int]$Release65) -gt 1) { throw 'Choose one installer revision' }
$revision = if ($Release65) { '65' } elseif ($Release64) { '64' } elseif ($Release63) { '63' } elseif ($Release61) { '61' }
if ($revision) {
    if (!$PriorDelivery -or !$Output) { throw 'Provide -PriorDelivery and -Output for release builds' }
    $priorFolder = (Resolve-Path -LiteralPath (Join-Path $PriorDelivery 'maxmade-7.0.6.MAX57')).Path
    $Output = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Output)
    if (Test-Path -LiteralPath $Output) { throw 'Select a fresh delivery directory' }
}
$prior = $env:PYTHONPATH
Push-Location -LiteralPath $Workspace
try {
    $out = "build/$Stage"
    $paths = @('build/max51-build-sources','build/max50-build-sources','build/max49-build-sources',
        'build/max48-build-sources','build/max47-build-sources','tools/issue81','tools','tools/python-libs',
        'build/max44-review/deps') + @(43..36 | ForEach-Object {"build/max$_-build-sources"})
    $env:PYTHONPATH = ($paths | ForEach-Object {(Resolve-Path -LiteralPath $_).Path}) -join ';'
    function Invoke-InstallerTest {
        python -B @args
        if ($LASTEXITCODE -ne 0) { throw "Installer test failed $args" }
    }
    if ($revision) {
        Invoke-InstallerTest "$PSScriptRoot/max61.py" build $out $revision
        Invoke-InstallerTest "$PSScriptRoot/max61.py" package $out $revision
    } else {
        Invoke-InstallerTest "$PSScriptRoot/build_fixture.py" $out
    }
    $env:PYTHONPATH = "$out/src;$env:PYTHONPATH"
    Invoke-InstallerTest "$out/src/verify_installer57_native.py" --stage $out
    if ($revision) {
        if ($Release65) {
            Invoke-InstallerTest "$PSScriptRoot/test_usb65.py" "$out/usb"
            Invoke-InstallerTest "$PSScriptRoot/test_max61.py" $out max64
        }
        if ($Release64 -or $Release65) { Invoke-InstallerTest "$PSScriptRoot/test_audio64.py" $out }
        if ($Release63 -or $Release64 -or $Release65) { Invoke-InstallerTest "$PSScriptRoot/test_restart.py" $out }
        foreach ($case in 'md','705md','max57') {
            Invoke-InstallerTest "$PSScriptRoot/test_max61.py" $out $case
        }
    } else {
        Invoke-InstallerTest "$PSScriptRoot/test_md.py" $out
    }
    Invoke-InstallerTest "$out/src/verify_installer57.py" --stage $out
    if ($revision) {
        Invoke-InstallerTest "$PSScriptRoot/deliver61.py" $out $Output $priorFolder $revision
    }
} finally {
    $env:PYTHONPATH = $prior
    Pop-Location
}
