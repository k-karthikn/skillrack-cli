# Standalone binary installer for Windows (PowerShell).
# Downloads the latest release zip (skillrack-cli-windows-latest.zip),
# unpacks it into the install root, and adds the root to the user PATH.
# Overrides: SKILLRACK_RELEASE_BASE, SKILLRACK_INSTALL_DIR.
$ErrorActionPreference = "Stop"

$Base = if ($env:SKILLRACK_RELEASE_BASE) { $env:SKILLRACK_RELEASE_BASE } else {
  "https://github.com/k-karthikn/skillrack-cli/releases/latest/download"
}
$Asset = "skillrack-cli-windows-latest.zip"
$Root = if ($env:SKILLRACK_INSTALL_DIR) { $env:SKILLRACK_INSTALL_DIR } else {
  Join-Path $env:LOCALAPPDATA "Programs\skillrack-cli"
}

$Tmp = Join-Path $env:TEMP "skillrack-cli-install-$PID"
New-Item -ItemType Directory -Force -Path $Tmp | Out-Null
$Archive = Join-Path $Tmp $Asset
try {
  Write-Host "downloading $Asset..."
  Invoke-WebRequest -UseBasicParsing "$Base/$Asset" -OutFile $Archive
  Add-Type -AssemblyName System.IO.Compression.FileSystem
  New-Item -ItemType Directory -Force -Path $Root | Out-Null
  Expand-Archive -Path $Archive -DestinationPath $Root
  $Bin = Join-Path $Root "skillrack-cli.exe"
  if (-not (Test-Path $Bin)) { throw "artifact has no skillrack-cli.exe at root" }
  & $Bin --version | Out-Null
  $UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
  if (-not $UserPath) { $UserPath = "" }
  if (($UserPath -split ";") -notcontains $Root) {
    [Environment]::SetEnvironmentVariable("Path", "$UserPath;$Root", "User")
    Write-Host "added $Root to your user PATH (open a NEW terminal to use it)"
  }
  Write-Host "installed skillrack-cli -> $Root"
  Write-Host "open a new terminal, then run: skillrack-cli status"
} finally {
  Remove-Item -Recurse -Force $Tmp -ErrorAction SilentlyContinue
}
