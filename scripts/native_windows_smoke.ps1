$ErrorActionPreference = 'Stop'
# Disposable Windows runner only; never install on a user's machine.
$root = Join-Path $PWD 'studio/src-tauri/target/release/bundle'
$packages = @(Get-ChildItem -LiteralPath $root -Recurse -File -Filter '*.exe')
if ($packages.Count -ne 1) { throw 'Expected exactly one NSIS installer' }
$installDir = Join-Path $env:RUNNER_TEMP ('fi-native-' + [Guid]::NewGuid().ToString('N'))
$installer = $null
$app = $null
try {
    # NSIS /D must be the final argument; its value must not be quoted.
    $installer = Start-Process -FilePath $packages[0].FullName -ArgumentList "/S /D=$installDir" -PassThru
    if (-not $installer.WaitForExit(90000)) { throw 'Installer exceeded deadline' }
    if ($installer.ExitCode -ne 0) { throw 'Installer returned failure' }
    $exe = Join-Path $installDir 'farsiintegrity-desktop.exe'
    if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) { throw 'Installed executable missing' }
    $app = Start-Process -FilePath $exe -PassThru
    $deadline = [DateTime]::UtcNow.AddSeconds(35)
    $found = $false
    do {
        $app.Refresh()
        if ($app.HasExited) { throw 'Native app exited before presenting its window' }
        if ($app.MainWindowHandle -ne [IntPtr]::Zero -and $app.MainWindowTitle -eq 'FarsiIntegrity Studio') {
            $found = $true
            break
        }
        Start-Sleep -Milliseconds 500
    } while ([DateTime]::UtcNow -lt $deadline)
    if (-not $found) { throw 'Native application window was not found' }
    Start-Sleep -Seconds 1
    $app.Refresh()
    if ($app.HasExited) { throw 'Application exited after startup' }
    Write-Output 'Installed native application presented its expected window'
} finally {
    foreach ($process in @($app, $installer)) {
        if ($null -ne $process) {
            $process.Refresh()
            if (-not $process.HasExited) {
                Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue
                $null = $process.WaitForExit(5000)
            }
            $process.Dispose()
        }
    }
    # The disposable runner is destroyed after the job; no uninstaller execution required.
}
