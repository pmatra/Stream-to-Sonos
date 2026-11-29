param(
    [string]$Python = 'python',
    [string]$Iscc = 'ISCC',
    [string]$OutputDir = (Join-Path $PSScriptRoot 'dist')
)

$ErrorActionPreference = 'Stop'
function Invoke-BuildStep {
    param([string]$Executable, [string[]]$Arguments)
    & $Executable @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Executable exited with code $LASTEXITCODE." }
}

$pythonCommand = (Get-Command $Python).Source
$installerCompiler = (Get-Command $Iscc).Source
$output = (New-Item -Path $OutputDir -ItemType Directory -Force).FullName
Push-Location $PSScriptRoot
try {
    $build = (New-Item -Path 'build' -ItemType Directory -Force).FullName
    $payload = (New-Item -Path (Join-Path $build 'payload') -ItemType Directory -Force).FullName
    $version = & $pythonCommand -c 'from stream_to_sonos import VERSION; print(VERSION)'
    if ($LASTEXITCODE -ne 0 -or $version -notmatch '^\d+\.\d+\.\d+$') { throw 'Invalid application version.' }
    Invoke-BuildStep $pythonCommand @('prepare_build.py', $payload)
    Invoke-BuildStep $pythonCommand @('-m','PyInstaller','--noconfirm','--onefile','--windowed',
        '--name','Stream to Sonos','--icon',(Join-Path $PSScriptRoot 'Stream to Sonos.ico'),
        '--version-file',(Join-Path $payload 'version-info.txt'),'--distpath',$payload,
        '--workpath',$build,'--specpath',$build,'--hidden-import','pystray._win32',
        '--exclude-module','cryptography','--exclude-module','setuptools','stream_to_sonos.py')
    Invoke-BuildStep $installerCompiler @('--quiet-progress', "--define=AppVersion=$version",
        "--define=Artifacts=$payload", "--output-dir=$output", (Join-Path $PSScriptRoot 'installer.iss'))
    Compress-Archive -LiteralPath (Join-Path $payload 'Stream to Sonos.exe'),
        (Join-Path $PSScriptRoot 'Setup.txt'),(Join-Path $PSScriptRoot 'LICENSE'),(Join-Path $payload 'Notices') `
        -DestinationPath (Join-Path $output "Stream-to-Sonos-Portable-$version-x64.zip") -Force
    Copy-Item -LiteralPath (Join-Path $payload 'Stream to Sonos.exe') -Destination $output -Force
}
finally {
    Pop-Location
}
