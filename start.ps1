$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root
if (-not (Test-Path ".venv")) { throw "尚未安装，请先运行 setup.ps1" }
Start-Job -ScriptBlock { param($path) Start-Sleep -Seconds 2; Start-Process "http://127.0.0.1:8000" } -ArgumentList $root | Out-Null
python -m uv run python manage.py collectstatic --noinput | Out-Null
python -m uv run waitress-serve --listen=127.0.0.1:8000 config.wsgi:application
