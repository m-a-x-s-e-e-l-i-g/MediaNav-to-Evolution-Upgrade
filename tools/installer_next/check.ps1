param([Parameter(Mandatory=$true)][string]$Workspace,
      [Parameter(Mandatory=$true)][string]$Stage)
$ErrorActionPreference = 'Stop'
if ($Stage -notmatch '^[a-zA-Z0-9_-]+$') { throw 'Use a fresh build directory name' }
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
    Invoke-InstallerTest "$PSScriptRoot/build_fixture.py" $out
    $env:PYTHONPATH = "$out/src;$env:PYTHONPATH"
    Invoke-InstallerTest "$out/src/verify_installer57_native.py" --stage $out
    Invoke-InstallerTest "$PSScriptRoot/test_md.py" $out
    Invoke-InstallerTest "$out/src/verify_installer57.py" --stage $out
} finally {
    $env:PYTHONPATH = $prior
    Pop-Location
}
