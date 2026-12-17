# Standalone binary installer for Windows (PowerShell).
# Downloads the matching release artifact, verifies SHA-256, unpacks it
# into a versioned dir, points `current` (junction) at it, and adds
# `current` to the user PATH. Re-running acts as a reinstall/repoint.
# Overrides: SKILLRACK_RELEASE_BASE, SKILLRACK_INSTALL_DIR.
$ErrorActionPreference = "Stop"

$Base = if ($env:SKILLRACK_RELEASE_BASE) { $env:SKILLRACK_RELEASE_BASE } else {
  "https://github.com/k-karthikn/skillrack-cli/releases/latest/download"
}
$Root = if ($env:SKILLRACK_INSTALL_DIR) { $env:SKILLRACK_INSTALL_DIR } else {
  Join-Path $env:LOCALAPPDATA "Programs\skillrack-cli"
}
$Platform = switch ($env:PROCESSOR_ARCHITECTURE) {
  "AMD64" { "windows-x64" }
  "ARM64" { "windows-arm64" }
  default { throw "unsupported architecture: $env:PROCESSOR_ARCHITECTURE" }
}

$Version = (Invoke-WebRequest -UseBasicParsing "$Base/version.txt").Content.Trim()
if (-not $Version) { throw "could not read latest version" }
$File = "skillrack-cli-$Platform-v$Version.zip"
$checksums = (Invoke-WebRequest -UseBasicParsing "$Base/SHA256SUMS").Content
$Expected = ($checksums -split "`n" | ForEach-Object { $p = $_.Trim() -split '\s+'; if ($p[1] -eq $File) { $p[0] } } | Select-Object -First 1)
if (-not $Expected) { throw "no artifact $File in this release" }

$Tmp = Join-Path $env:TEMP "skillrack-cli-install-$PID"
New-Item -ItemType Directory -Force -Path $Tmp | Out-Null
try {
  $Archive = Join-Path $Tmp $File
  Write-Host "downloading $File (v$Version)..."
  Invoke-WebRequest -UseBasicParsing "$Base/$File" -OutFile $Archive
  $Actual = (Get-FileHash -Algorithm SHA256 $Archive).Hash.ToLower()
  if ($Actual -ne $Expected.ToLower()) { throw "SHA-256 mismatch, refusing to install" }

  $VersionsDir = Join-Path $Root "versions"
  New-Item -ItemType Directory -Force -Path $VersionsDir | Out-Null
  $VersionDir = Join-Path $VersionsDir $Version
  if (-not (Test-Path $VersionDir)) {
    $Staging = Join-Path $VersionsDir ".staging-$PID"
    New-Item -ItemType Directory -Force -Path $Staging | Out-Null
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $Zip = [System.IO.Compression.ZipFile]::OpenRead($Archive)
    try {
      foreach ($Entry in $Zip.Entries) {
        $Name = $Entry.FullName -replace '\\', '/'
        if ($Name.StartsWith('/') -or $Name -match '^[A-Za-z]:' -or (($Name -split '/') -contains '..')) {
          throw "unsafe archive path: $Name"
        }
        if (((($Entry.ExternalAttributes -shr 16) -band 0xF000)) -eq 0xA000) {
          throw "refusing symlink in archive: $Name"
        }
      }
    } finally {
      $Zip.Dispose()
    }
    Expand-Archive -Path $Archive -DestinationPath $Staging
    if (-not (Test-Path (Join-Path $Staging "skillrack-cli.exe"))) {
      throw "artifact has no skillrack-cli.exe at its root"
    }
    Move-Item $Staging $VersionDir
  } else {
    Write-Host "version $Version already installed; repointing current"
  }

  $Current = Join-Path $Root "current"
  if (Test-Path $Current) {
    try {
      $Old = Split-Path (Get-Item $Current).LinkTarget -Leaf
      if ($Old -and $Old -ne $Version) { Set-Content -Path (Join-Path $Root "previous.txt") -Value $Old }
    } catch { Write-Host "note: could not record previous version for rollback" }
    cmd /c rmdir "$Current" | Out-Null
  }
  New-Item -ItemType Junction -Path $Current -Target $VersionDir | Out-Null

  $UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
  if (($UserPath -split ";") -notcontains $Current) {
    [Environment]::SetEnvironmentVariable("Path", "$UserPath;$Current", "User")
    Write-Host "added $Current to your user PATH (open a NEW terminal to use it)"
  }
  & (Join-Path $VersionDir "skillrack-cli.exe") --version
  Write-Host "installed skillrack-cli $Version -> $Current"
  Write-Host "open a new terminal, then run: skillrack-cli status"
} finally {
  Remove-Item -Recurse -Force $Tmp -ErrorAction SilentlyContinue
}
