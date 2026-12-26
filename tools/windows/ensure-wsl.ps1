[CmdletBinding()]
param(
    [switch]$ElevatedInstall
)

$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $false

function ConvertFrom-WslLine([string]$Line) {
    $cleanLine = $Line.Replace([string][char]0, "").Trim()
    return $cleanLine -replace '^\*\s*', ''
}

$wslCommand = Get-Command wsl.exe -ErrorAction SilentlyContinue
if ($null -eq $wslCommand) {
    $systemWsl = Join-Path $env:SystemRoot "System32\wsl.exe"
    if (Test-Path $systemWsl) {
        $wsl = $systemWsl
    }
    else {
        Write-Host "WSL was not found. Open Administrator PowerShell and run:"
        Write-Host "  wsl --install -d Ubuntu"
        exit 1
    }
}
else {
    $wsl = $wslCommand.Source
}

Write-Host "Checking whether Ubuntu is already installed..."
$distributionOutput = & $wsl --list --quiet 2>$null
$distributions = @(
    $distributionOutput |
        ForEach-Object { ConvertFrom-WslLine ([string]$_) } |
        Where-Object { $_ }
)
$ubuntuDistributions = @(
    $distributions | Where-Object { $_ -match '^Ubuntu(?:-\d{2}\.\d{2})?$' }
)
if ($ubuntuDistributions.Count -gt 0) {
    Write-Host "Ubuntu is already installed; skipping WSL installation."
    exit 0
}

if (-not $ElevatedInstall) {
    Write-Host "Ubuntu is missing. Requesting Administrator approval..."
    $arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`" -ElevatedInstall"
    try {
        $adminProcess = Start-Process `
            -FilePath "powershell.exe" `
            -ArgumentList $arguments `
            -Verb RunAs `
            -Wait `
            -PassThru `
            -ErrorAction Stop
    }
    catch [System.ComponentModel.Win32Exception] {
        Write-Host "Administrator approval was cancelled or failed."
        Write-Host "Open Administrator PowerShell and run:"
        Write-Host "  wsl --install -d Ubuntu"
        exit 1
    }
    exit $adminProcess.ExitCode
}

$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($identity)
if (-not $principal.IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator
)) {
    Write-Host "The installation helper did not start with Administrator rights."
    exit 1
}

Write-Host "Installing Ubuntu from this Administrator PowerShell window..."
& $wsl --install --distribution Ubuntu --no-launch
if ($LASTEXITCODE -ne 0) {
    Write-Host "Ubuntu installation did not complete."
    Write-Host "Run 'wsl --install -d Ubuntu' in Administrator PowerShell."
    exit $LASTEXITCODE
}

Write-Host "Ubuntu installation completed. Restart Windows if prompted."
Write-Host "Then open Ubuntu once to create its Linux user."
exit 0
