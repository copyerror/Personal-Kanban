$ErrorActionPreference = "Stop"
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) { Write-Host "正在安装 uv..."; python -m pip install --user uv }
python -m uv sync --dev
python -m uv run python manage.py migrate
Write-Host "安装完成。以后运行 .\start.ps1"
