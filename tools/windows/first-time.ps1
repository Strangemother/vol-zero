[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $false

function ConvertFrom-WslLine([string]$Line) {
    $cleanLine = $Line.Replace([string][char]0, "").Trim()
    return $cleanLine -replace '^\*\s*', ''
}

function Write-WslSetupInstructions {
    Write-Host "WSL2 with Ubuntu is required for Windows first-time setup."
    Write-Host "In an Administrator PowerShell window, run:"
    Write-Host "  wsl --install -d Ubuntu"
    Write-Host "If prompted, restart Windows. Open Ubuntu once, create its Linux"
    Write-Host "user, then run 'tool first-time' again from the repository."
    Write-Host "Guide: docs/windows-wsl.md"
}

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..\")).Path
$wslCommand = Get-Command wsl.exe -ErrorAction SilentlyContinue

Write-Host "Windows first-time checklist"
Write-Host "Read docs/windows-wsl.md for the WSL setup and first-run account steps."
Write-Host "[1/5] Checking that WSL is available..."
if ($null -eq $wslCommand) {
    Write-WslSetupInstructions
    exit 1
}
$wsl = $wslCommand.Source
Write-Host "  WSL command found."

Write-Host "[2/5] Checking for an installed Ubuntu distribution..."
$distributionOutput = & $wsl --list --quiet 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-WslSetupInstructions
    exit 1
}
$distributions = @(
    $distributionOutput |
        ForEach-Object { ConvertFrom-WslLine ([string]$_) } |
        Where-Object { $_ }
)
$ubuntuDistributions = @(
    $distributions | Where-Object { $_ -match '^Ubuntu(?:-\d{2}\.\d{2})?$' }
)
if ($ubuntuDistributions.Count -eq 0) {
    Write-WslSetupInstructions
    exit 1
}
$distribution = $ubuntuDistributions |
    Where-Object { $_ -eq "Ubuntu" } |
    Select-Object -First 1
if ([string]::IsNullOrWhiteSpace($distribution)) {
    $distribution = $ubuntuDistributions[0]
}
Write-Host "  Found $distribution."

Write-Host "[3/5] Checking the Ubuntu WSL version..."
$verboseOutput = & $wsl --list --verbose 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Could not read the WSL distribution version."
    Write-Host "Run 'wsl --list --verbose' in PowerShell and ensure Ubuntu uses version 2."
    exit 1
}
$versionPattern = "^\*?\s*$([regex]::Escape($distribution))\s+\S+\s+(?<Version>[12])\s*$"
$versionLine = $verboseOutput |
    Where-Object { (ConvertFrom-WslLine ([string]$_)) -match $versionPattern } |
    Select-Object -First 1
if ($null -eq $versionLine) {
    Write-Host "Could not determine the WSL version for $distribution."
    Write-Host "Run 'wsl --list --verbose' in PowerShell and ensure Ubuntu uses version 2."
    exit 1
}
$normalizedVersionLine = ConvertFrom-WslLine ([string]$versionLine)
if ($normalizedVersionLine -match $versionPattern) {
    $wslVersion = $Matches.Version
}
else {
    Write-Host "Could not determine the WSL version for $distribution."
    exit 1
}
if ($wslVersion -eq "1") {
    Write-Host "  Ubuntu is WSL1; attempting to convert it to WSL2..."
    & $wsl --set-version $distribution 2
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Conversion failed. Run these commands in PowerShell, then retry:"
        Write-Host "  wsl --update"
        Write-Host "  wsl --set-version $distribution 2"
        exit 1
    }
}
Write-Host "  Ubuntu is using WSL2."

Write-Host "[4/5] Checking Python 3 inside Ubuntu..."
& $wsl --distribution $distribution --exec sh -lc "command -v python3" *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host "  Python 3 is missing; installing it inside Ubuntu..."
    & $wsl --distribution $distribution --user root --exec apt-get update
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Could not update Ubuntu packages. Open Ubuntu and run:"
        Write-Host "  sudo apt update && sudo apt install -y python3"
        exit 1
    }
    & $wsl --distribution $distribution --user root --exec apt-get install -y python3
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Could not install Python 3. Open Ubuntu and run:"
        Write-Host "  sudo apt install -y python3"
        exit 1
    }
}
Write-Host "  Python 3 is available."

Write-Host "[5/5] Checking that Ubuntu can access this checkout..."
$wslProjectRoot = & $wsl --distribution $distribution --exec wslpath -a $projectRoot
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($wslProjectRoot)) {
    Write-Host "Could not translate the repository path for WSL."
    Write-Host "See docs/windows-wsl.md and try a checkout under your WSL home directory."
    exit 1
}
$wslProjectRoot = ([string]$wslProjectRoot).Trim()
$wslFirstTimeScript = "$wslProjectRoot/tools/first_time.py"
& $wsl --distribution $distribution --exec test -f $wslFirstTimeScript
if ($LASTEXITCODE -ne 0) {
    Write-Host "The repository is not accessible at $wslProjectRoot inside WSL."
    Write-Host "See docs/windows-wsl.md for checkout and path guidance."
    exit 1
}

Write-Host "Starting the Ubuntu bootstrap. It will install Linux packages and Nim,"
Write-Host "obtain kernel dependencies, build the ISO, and run QEMU."
Write-Host "Ubuntu may ask for your Linux password when installing packages."
& $wsl --distribution $distribution --cd $wslProjectRoot --exec python3 tools/first_time.py
exit $LASTEXITCODE
