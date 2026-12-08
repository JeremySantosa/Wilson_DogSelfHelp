$ErrorActionPreference = "Stop"

$projectRoot = $PSScriptRoot
$buildEnvironment = Join-Path $projectRoot ".build-venv"
$pythonExe = Join-Path $buildEnvironment "Scripts\python.exe"
$appScript = Join-Path $projectRoot "app.py"
$buildRoot = Join-Path $projectRoot "build"
$workPath = Join-Path $buildRoot "pyinstaller-work"
$specPath = Join-Path $buildRoot "spec"
$configPath = Join-Path $buildRoot "pyinstaller-config"
$buildLog = Join-Path $buildRoot "pyinstaller-output.log"
$distPath = Join-Path $projectRoot "dist"
$appName = "ReminderPet"
# The app was called WilsonDogSelfHelp before; its startup entry is replaced below.
$legacyAppName = "WilsonDogSelfHelp"
$outputFolder = Join-Path $distPath $appName
$outputExe = Join-Path $outputFolder "$appName.exe"

foreach ($processName in $appName, $legacyAppName) {
    if (Get-Process -Name $processName -ErrorAction SilentlyContinue) {
        throw "Close $processName.exe (right-click its tray icon and choose Quit) before rebuilding, then run this script again."
    }
}
if (-not (Test-Path -LiteralPath $pythonExe)) {
    throw "Build Python is missing. Create .build-venv in this folder and install requirements-build.txt."
}

$previousErrorActionPreference = $ErrorActionPreference
$ErrorActionPreference = "Continue"
& $pythonExe -c "import PyInstaller, PySide6" 2>&1 | Out-Null
$dependencyCheckExitCode = $LASTEXITCODE
$ErrorActionPreference = $previousErrorActionPreference
if ($dependencyCheckExitCode -ne 0) {
    throw "The .build-venv environment is missing PyInstaller or PySide6. Install requirements-build.txt there, then retry."
}

New-Item -ItemType Directory -Path $buildRoot, $workPath, $specPath, $configPath, $distPath -Force | Out-Null

$previousConfigPath = $env:PYINSTALLER_CONFIG_DIR
$env:PYINSTALLER_CONFIG_DIR = $configPath
$previousErrorActionPreference = $ErrorActionPreference
$ErrorActionPreference = "Continue"
try {
    & $pythonExe -m PyInstaller --noconfirm --onedir --windowed `
        --name $appName --distpath $distPath `
        --workpath $workPath --specpath $specPath `
        $appScript 2>&1 | Tee-Object -FilePath $buildLog
    $pyinstallerExitCode = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $previousErrorActionPreference
    if ($null -eq $previousConfigPath) {
        Remove-Item Env:PYINSTALLER_CONFIG_DIR -ErrorAction SilentlyContinue
    } else {
        $env:PYINSTALLER_CONFIG_DIR = $previousConfigPath
    }
}

if ($pyinstallerExitCode -ne 0) {
    Write-Host "PyInstaller output is saved to $buildLog"
    Get-Content -LiteralPath $buildLog -Tail 80
    throw "PyInstaller failed with exit code $pyinstallerExitCode."
}

if (-not (Test-Path -LiteralPath $outputExe)) {
    throw "PyInstaller completed, but the expected executable wasn't created at $outputExe."
}

$oldSingleFileExe = Join-Path $distPath "$legacyAppName.exe"
if (Test-Path -LiteralPath $oldSingleFileExe) {
    Remove-Item -LiteralPath $oldSingleFileExe -Force
}

# If the app starts with Windows (under either name), point startup at the new build.
$runKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run"
$startupEntries = Get-ItemProperty -Path $runKey -ErrorAction SilentlyContinue
$hasStartup = $startupEntries -and (
    $startupEntries.PSObject.Properties.Name -contains $appName -or
    $startupEntries.PSObject.Properties.Name -contains $legacyAppName
)
if ($hasStartup) {
    try {
        Set-ItemProperty -Path $runKey -Name $appName -Value ('"' + $outputExe + '"')
        Remove-ItemProperty -Path $runKey -Name $legacyAppName -ErrorAction SilentlyContinue
    } catch {
        Write-Warning "The app was built, but Windows startup couldn't be updated. Run the new executable once to refresh it."
    }
}

Write-Host "Built: $outputExe"
Write-Host "Keep all files in dist\$appName together."
$legacyFolder = Join-Path $distPath $legacyAppName
if (Test-Path -LiteralPath $legacyFolder) {
    Write-Host "The old build in dist\$legacyAppName is no longer used; you can delete it."
}
Write-Host "All configured build paths are inside $projectRoot."
