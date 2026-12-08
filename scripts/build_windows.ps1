# Build a portable LucidFocus.exe directory on Windows x64.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root
$Python = if ($env:PYTHON_BIN) { $env:PYTHON_BIN } else { "py" }
$PythonArgs = @()
if ([System.IO.Path]::GetFileNameWithoutExtension($Python) -eq "py") {
    $PythonArgs += "-3.12"
}
$Version = (& $Python @PythonArgs -c "import pathlib,re; print(re.search(r'__version__ = \"([^\"]+)\"', pathlib.Path('lucidfocus/__init__.py').read_text()).group(1))").Trim()

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    & $Python @PythonArgs -m venv .venv
}
& ".venv\Scripts\python.exe" -m pip install --upgrade pip wheel
& ".venv\Scripts\python.exe" -m pip install -r requirements-build.txt

$env:QT_QPA_PLATFORM = "offscreen"
& ".venv\Scripts\python.exe" tools/make_icon.py
Remove-Item Env:QT_QPA_PLATFORM

New-Item -ItemType Directory -Force -Path .pyinstaller, .tmp, dist | Out-Null
$env:PYINSTALLER_CONFIG_DIR = Join-Path $Root ".pyinstaller"
$env:TMPDIR = Join-Path $Root ".tmp"
& ".venv\Scripts\pyinstaller.exe" --noconfirm --clean LucidFocus.spec

$Bundle = "dist\LucidFocus"
if (-not (Test-Path "$Bundle\LucidFocus.exe")) {
    throw "Build failed: $Bundle\LucidFocus.exe not found"
}
Copy-Item LICENSE, THIRD_PARTY_NOTICES.md, README.md $Bundle -Force
$Zip = "dist\LucidFocus-$Version-windows-x64.zip"
if (Test-Path $Zip) { Remove-Item $Zip }
Compress-Archive -Path $Bundle -DestinationPath $Zip -CompressionLevel Optimal
Write-Host ""
Write-Host "Built:"
Get-Item "$Bundle\LucidFocus.exe", $Zip | Format-Table Name, Length, FullName
