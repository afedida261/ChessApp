# Check if venv exists, if not create it
if (-not (Test-Path "venv")) {
    Write-Host "Creating virtual environment..."
    python -m venv venv
}

# Activate venv and install requirements
Write-Host "Activating virtual environment and installing requirements..."
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

Write-Host "Setup complete."
