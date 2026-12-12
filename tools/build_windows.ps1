# Run from a Python environment that already has the project and PyInstaller installed.
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    python -m PyInstaller --noconfirm --clean --onedir --name ColorSplit-3D `
        --collect-submodules colorsplit tools/gui_entry.py
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed ($LASTEXITCODE)" }

    $app = './dist/ColorSplit-3D/ColorSplit-3D.exe'
    & $app split --help
    if ($LASTEXITCODE -ne 0) { throw "Packaged CLI smoke test failed ($LASTEXITCODE)" }

    $oldQt = $env:QT_QPA_PLATFORM
    try {
        $env:QT_QPA_PLATFORM = 'offscreen'
        & $app --verify-gui-launch
        if ($LASTEXITCODE -ne 0) { throw "Packaged Qt smoke test failed ($LASTEXITCODE)" }
    } finally {
        $env:QT_QPA_PLATFORM = $oldQt
    }

    $tmp = Join-Path ([System.IO.Path]::GetTempPath()) ([System.Guid]::NewGuid().ToString())
    New-Item -ItemType Directory -Path $tmp | Out-Null
    try {
        python -c "from benchmarks.controls import generate; from pathlib import Path; import sys; generate(Path(sys.argv[1]))" $tmp
        if ($LASTEXITCODE -ne 0) { throw "Could not generate the positive-control model ($LASTEXITCODE)" }
        $archive = Join-Path $tmp 'check.zip'
        & $app split (Join-Path $tmp 'control__stacked-two.glb') --output $archive
        if (($LASTEXITCODE -ne 0) -or (-not (Test-Path -LiteralPath $archive))) {
            throw 'Packaged executable did not export the positive-control bundle'
        }
        python -m zipfile -t $archive
        if ($LASTEXITCODE -ne 0) { throw "Invalid positive-control bundle ($LASTEXITCODE)" }
    } finally {
        Remove-Item -LiteralPath $tmp -Recurse -Force
    }
} finally {
    Pop-Location
}
