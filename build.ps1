# Builds the game into dist/PitsOfTheMysticTitan/ (one-folder PyInstaller build). Zip that folder to share it.
# Usage (from the repo root):  ./build.ps1            -> windowed exe
#                              ./build.ps1 -Console   -> exe with a console (shows prints and import errors)
param([switch]$Console)

# No $ErrorActionPreference = 'Stop': PowerShell 5.1 would turn pip/PyInstaller's stderr log into a fatal error.
# Failures are caught through $LASTEXITCODE instead.
$root = $PSScriptRoot
$py = Join-Path $root 'venv/Scripts/python.exe'
$name = 'PitsOfTheMysticTitan'
$dist = Join-Path $root "dist/$name"

& $py -c "import PyInstaller" 2> $null
if ($LASTEXITCODE -ne 0) {
    & $py -m pip install pyinstaller
    if ($LASTEXITCODE -ne 0) { throw "pip install pyinstaller failed" }
}

$piArgs = @('main.py', '--name', $name, '--noconfirm', '--contents-directory', '.',
          '--hidden-import', 'OpenGL.platform.win32', '--collect-submodules', 'OpenGL.arrays')
if (-not $Console) { $piArgs += '--windowed' }

Push-Location $root
try {
    & $py -m PyInstaller @piArgs
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed ($LASTEXITCODE)" }

    # Copy only the runtime assets (no .psd sources, .py, shortcuts)
    $exts = '.png', '.jpg', '.wav', '.mp3', '.ogg', '.otf', '.ttf'
    foreach ($folder in 'images', 'sounds', 'fonts') {
        Get-ChildItem (Join-Path $root $folder) -Recurse -File | Where-Object { $exts -contains $_.Extension.ToLower() } | ForEach-Object {
            $target = Join-Path $dist ($_.FullName.Substring($root.Length + 1))
            New-Item -ItemType Directory -Force (Split-Path $target) | Out-Null
            Copy-Item $_.FullName $target -Force
        }
    }
    Write-Host "Built: $dist\$name.exe"
}
finally { Pop-Location }
