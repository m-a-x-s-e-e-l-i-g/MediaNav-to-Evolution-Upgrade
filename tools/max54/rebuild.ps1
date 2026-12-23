param([string]$PlayerTag, [string]$PlayerLock, [string]$PlayerCache)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location -LiteralPath $root
$stage = 'build/max54-video-01'
foreach ($name in @($stage,'build/issue92/max54/snurkplayer','build/max54-delivery/SnurkPlayer-source.zip','build/max54-delivery/SnurkPlayer-wince-mips.zip','build/max54-delivery/maxmade-7.0.6.MAX54','build/max54-delivery/maxmade-7.0.6.MAX54.zip',
                    'build/max54-delivery/MAX54-video-sources.zip','build/max54-delivery/MAX54-USB-video-tests.zip')) {
    if (Test-Path -LiteralPath $name) { throw "Use a fresh build workspace. Already present $name" }
}
$env:PYTHONPATH = ((@($PSScriptRoot,'build/max51-build-sources','build/max50-build-sources','build/max49-build-sources','build/max48-build-sources','build/max47-build-sources','tools/issue81','tools','tools/python-libs','build/max44-review/deps') + @(43..36 | ForEach-Object {"build/max$_-build-sources"})) | ForEach-Object {(Resolve-Path -LiteralPath $_).Path}) -join ';'
function Invoke-Max54Python {
    python @args
    if ($LASTEXITCODE -ne 0) { throw "MAX54 step failed $args" }
}

$resolve = @("$PSScriptRoot/snurkplayer.py", '--out', 'build/issue92/max54/snurkplayer')
if ($PlayerTag) { $resolve += @('--tag', $PlayerTag) }
if ($PlayerLock) { $resolve += @('--locked', $PlayerLock) }
if ($PlayerCache) { $resolve += @('--cache', $PlayerCache) }
Invoke-Max54Python @resolve
Invoke-Max54Python "$PSScriptRoot/build_browser.py"
Invoke-Max54Python "$PSScriptRoot/build_max54.py" --output $stage
foreach ($test in @('test_packs','test_media','test_controls','test_corners')) {
    Invoke-Max54Python "build/max47-build-sources/$test.py" $stage
}
foreach ($test in @('build/max42-build-sources/verify_last_source.py','build/max48-build-sources/verify_usb_content_change.py',"$PSScriptRoot/verify_installer54.py","$PSScriptRoot/verify_installer54_native.py","$PSScriptRoot/package_max54.py")) {
    Invoke-Max54Python $test --stage $stage
}
Invoke-Max54Python 'build/max51-build-sources/test_avrcp51.py' $stage
Invoke-Max54Python "$PSScriptRoot/test_issue95.py" $stage
Invoke-Max54Python 'build/max48-build-sources/test_scope.py' $stage
foreach ($test in @('test_moon','test_night','test_v3')) {
    Invoke-Max54Python "build/max49-build-sources/$test.py" $stage
}
Invoke-Max54Python "$PSScriptRoot/video54.py" $stage
foreach ($group in @('extended','display','hd')) {
    Invoke-Max54Python "$PSScriptRoot/extended.py" $stage $group
}
Invoke-Max54Python "$PSScriptRoot/deliver.py" $stage
