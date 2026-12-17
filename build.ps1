param([string]$BuildRoot = "$PSScriptRoot/build")
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
python -m PyInstaller --noconfirm --windowed --onedir --name NEUROVERSE --exclude-module jax --exclude-module jaxlib --exclude-module scipy --collect-data mediapipe --add-data "$PSScriptRoot/portal.png;." --distpath "$BuildRoot/dist" --workpath "$BuildRoot/temp" --specpath "$BuildRoot" "$PSScriptRoot/main.py"
