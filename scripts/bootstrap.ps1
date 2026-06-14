python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
if (!(Test-Path .env)) {
  Copy-Item .env.example .env
}
Write-Host "PowerMail AI is ready. Add your keys to .env, then run scripts\run_api.ps1."
