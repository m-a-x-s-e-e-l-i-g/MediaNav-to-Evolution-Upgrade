param([string]$PlayerTag, [string]$PlayerLock, [string]$PlayerCache)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location -LiteralPath $root
$stage = 'build/max57-stable-video-01'
foreach ($name in @($stage,'build/issue92/max57-stable/snurkplayer','build/max57-stable-delivery/SnurkPlayer-source.zip','build/max57-stable-delivery/SnurkPlayer-wince-mips.zip','build/max57-stable-delivery/maxmade-7.0.6.MAX57','build/max57-stable-delivery/maxmade-7.0.6.MAX57.zip',
                    'build/max57-stable-delivery/MAX57-video-sources.zip','build/max57-stable-delivery/MAX57-USB-video-tests.zip')) {
    if (Test-Path -LiteralPath $name) { throw "Use a fresh build workspace. Already present $name" }
}
$env:PYTHONPATH = ((@($PSScriptRoot,'build/max51-build-sources','build/max50-build-sources','build/max49-build-sources','build/max48-build-sources','build/max47-build-sources','tools/issue81','tools','tools/python-libs','build/max44-review/deps') + @(43..36 | ForEach-Object {"build/max$_-build-sources"})) | ForEach-Object {(Resolve-Path -LiteralPath $_).Path}) -join ';'
function Invoke-Max57Python {
    python @args
    if ($LASTEXITCODE -ne 0) { throw "MAX57 step failed $args" }
}

$resolve = @("$PSScriptRoot/snurkplayer.py", '--out', 'build/issue92/max57-stable/snurkplayer')
if ($PlayerTag) { $resolve += @('--tag', $PlayerTag) }
if ($PlayerLock) { $resolve += @('--locked', $PlayerLock) }
if ($PlayerCache) { $resolve += @('--cache', $PlayerCache) }
Invoke-Max57Python @resolve
Invoke-Max57Python "$PSScriptRoot/build_browser.py"
Invoke-Max57Python "$PSScriptRoot/build_max57.py" --output $stage
foreach ($test in @('test_packs','test_media','test_controls','test_corners')) {
    Invoke-Max57Python "build/max47-build-sources/$test.py" $stage
}
foreach ($test in @('build/max42-build-sources/verify_last_source.py','build/max48-build-sources/verify_usb_content_change.py',"$PSScriptRoot/verify_installer57.py","$PSScriptRoot/verify_installer57_native.py","$PSScriptRoot/package_max57.py")) {
    Invoke-Max57Python $test --stage $stage
}
Invoke-Max57Python 'build/max51-build-sources/test_avrcp51.py' $stage
Invoke-Max57Python "$PSScriptRoot/test_issue95.py" $stage
Invoke-Max57Python 'build/max48-build-sources/test_scope.py' $stage
foreach ($test in @('test_moon','test_night','test_v3')) {
    Invoke-Max57Python "build/max49-build-sources/$test.py" $stage
}
Invoke-Max57Python "$PSScriptRoot/video57.py" $stage
foreach ($group in @('extended','display','hd')) {
    Invoke-Max57Python "$PSScriptRoot/extended.py" $stage $group
}
Invoke-Max57Python "$PSScriptRoot/deliver.py" $stage
