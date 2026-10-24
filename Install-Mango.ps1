$ErrorActionPreference = 'Stop'
$sourcePath = Join-Path $PSScriptRoot 'dist\Mango'
$destinationPath = Join-Path $env:LOCALAPPDATA 'Programs\Mango'
if (-not (Test-Path -LiteralPath (Join-Path $sourcePath 'Mango.exe'))) { throw 'Build dist\Mango first.' }
New-Item -ItemType Directory -Force -Path $destinationPath | Out-Null
Copy-Item -Path (Join-Path $sourcePath '*') -Destination $destinationPath -Recurse -Force
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Programs')) 'Mango.lnk'))
$shortcut.TargetPath = Join-Path $destinationPath 'Mango.exe'
$shortcut.WorkingDirectory = $destinationPath
$shortcut.Save()
Write-Output "Installed Mango to $destinationPath. Launch from Start."
