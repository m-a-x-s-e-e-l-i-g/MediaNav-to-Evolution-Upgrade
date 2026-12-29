param([Parameter(Mandatory=$true)][string]$Workspace,
      [Parameter(Mandatory=$true)][string]$Stage,
      [switch]$Release61, [switch]$Release63, [switch]$Release64, [switch]$Release65,
      [string]$PriorDelivery, [string]$Output, [ValidateRange(65,99)][int]$Revision,
      [string]$PlayerLock, [string]$PlayerCache)
$ErrorActionPreference = 'Stop'
if ($Stage -notmatch '^[a-zA-Z0-9_-]+$') { throw 'Use a fresh build directory name' }
$selected = @($Release61, $Release63, $Release64, $Release65, $Revision) | Where-Object { $_ }
if (@($selected).Count -gt 1) { throw 'Choose one installer revision' }
$version = if ($Revision) { $Revision } elseif ($Release65) { 65 } elseif ($Release64) { 64 } elseif ($Release63) { 63 } elseif ($Release61) { 61 }
$playerArgs = @()
if ($PlayerCache -and !$PlayerLock) { throw 'Offline mode requires -PlayerLock' }
if ($PlayerLock) { $playerArgs += @('--player-lock', (Resolve-Path -LiteralPath $PlayerLock).Path) }
if ($PlayerCache) { $playerArgs += @('--player-cache', (Resolve-Path -LiteralPath $PlayerCache).Path) }
if ($version) {
    if (!$Output) { throw 'Provide -Output for release builds' }
    $priorFolder = '-'
    if ($version -lt 65 -or $version -eq 67) {
        if (!$PriorDelivery) { throw 'Legacy builds need -PriorDelivery' }
        $priorFolder = (Resolve-Path -LiteralPath (Join-Path $PriorDelivery 'maxmade-7.0.6.MAX57')).Path
    }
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
    if ($version) {
        Invoke-InstallerTest "$PSScriptRoot/max61.py" build $out $version @playerArgs
        Invoke-InstallerTest "$PSScriptRoot/max61.py" package $out $version
    } else {
        Invoke-InstallerTest "$PSScriptRoot/build_fixture.py" $out @playerArgs
    }
    $env:PYTHONPATH = "$out/src;$env:PYTHONPATH"
    Invoke-InstallerTest "$out/src/verify_installer57_native.py" --stage $out
    if ($version) {
        if ($version -ge 65 -and $version -ne 67) {
            Invoke-InstallerTest "$PSScriptRoot/test_usb65.py" "$out/usb"
            Invoke-InstallerTest "$PSScriptRoot/test_max61.py" $out max64
            if ($version -ge 66) { Invoke-InstallerTest "$PSScriptRoot/test_max61.py" $out max65 }
        }
        if ($version -eq 67) { Invoke-InstallerTest "$PSScriptRoot/test_micom67.py" $out }
        elseif ($version -ge 64) { Invoke-InstallerTest "$PSScriptRoot/test_audio64.py" $out }
        if ($version -ge 63) { Invoke-InstallerTest "$PSScriptRoot/test_restart.py" $out }
        foreach ($case in 'md','705md','max57') {
            Invoke-InstallerTest "$PSScriptRoot/test_max61.py" $out $case
        }
    } else {
        Invoke-InstallerTest "$PSScriptRoot/test_md.py" $out
    }
    Invoke-InstallerTest "$out/src/verify_installer57.py" --stage $out
    if ($version) {
        Invoke-InstallerTest "$PSScriptRoot/deliver61.py" $out $Output $priorFolder $version
    }
} finally {
    $env:PYTHONPATH = $prior
    Pop-Location
}
