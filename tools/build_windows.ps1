# Run from a Python environment that already has the project and PyInstaller installed.
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    python -m PyInstaller --noconfirm --clean --onedir --name ColorSplit-3D `
        --collect-submodules colorsplit tools/gui_entry.py
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed ($LASTEXITCODE)" }

    $tmp = Join-Path ([System.IO.Path]::GetTempPath()) ([System.Guid]::NewGuid().ToString())
    New-Item -ItemType Directory -Path $tmp | Out-Null
    try {
        $portable = Join-Path $tmp 'ColorSplit-3D-win-x64.zip'
        [System.IO.Compression.ZipFile]::CreateFromDirectory((Resolve-Path './dist/ColorSplit-3D').Path, $portable)
        $unpacked = Join-Path $tmp 'portable'
        [System.IO.Compression.ZipFile]::ExtractToDirectory($portable, $unpacked)
        $app = Join-Path $unpacked 'ColorSplit-3D.exe'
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

        python -c "from benchmarks.controls import generate; from pathlib import Path; import sys; generate(Path(sys.argv[1]))" $tmp
        if ($LASTEXITCODE -ne 0) { throw "Could not generate the positive-control model ($LASTEXITCODE)" }
        foreach ($nozzle in @('0.2', '0.4')) {
            $archive = Join-Path $tmp "check-$nozzle.zip"
            & $app split (Join-Path $tmp 'control__stacked-two.glb') --nozzle $nozzle --output $archive
            if ($LASTEXITCODE -ne 0) { throw "Packaged export failed for the $nozzle mm control" }

            $auditJson = python -m benchmarks.verify_exports --bundle $archive
            if ($LASTEXITCODE -ne 0) {
                $auditJson | Write-Output
                throw "Independent bundle audit failed for the $nozzle mm control"
            }
            $audit = $auditJson | ConvertFrom-Json
            $expectedColors = @('#327CE7', '#EE4238')
            $colorDiff = Compare-Object $expectedColors @($audit.assembly_colors)
            if ($colorDiff) {
                $auditJson | Write-Output
                throw "Packaged export changed the control's assembly colors at $nozzle mm"
            }
            Write-Output "Verified the $nozzle mm control's exported solids and colors"
        }
        Copy-Item -LiteralPath $portable -Destination ./dist/ColorSplit-3D-win-x64.zip -Force
    } finally {
        Remove-Item -LiteralPath $tmp -Recurse -Force
    }
} finally {
    Pop-Location
}
