$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
python -m venv .venv-build
& .\.venv-build\Scripts\python.exe -m pip install --upgrade pip
& .\.venv-build\Scripts\python.exe -m pip install -r requirements-build.txt
& .\.venv-build\Scripts\python.exe -m PyInstaller --noconfirm --clean --distpath dist --workpath build packaging\nexus_agent.spec
Write-Host "Built dist\NexusConnectAgent.exe"
