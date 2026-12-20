$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
$python=".\.venv\Scripts\python.exe"
function New-LabKey {
    & $python -c "import secrets;print(secrets.token_hex(32))"
}
$env:ENVIRONMENT="development"
$env:PROTOTYPE_ASSESSMENT="true"
$env:TRUSTPAY_LAB="1"
$env:LAB_SIGN=New-LabKey
$env:LAB_SEAL=New-LabKey
$env:RECIPIENT_HMAC_KEY=New-LabKey
$env:DATABASE_URL="sqlite:///$env:TEMP/trustpay-demo-$([guid]::NewGuid()).db"
& $python -m alembic upgrade head
if ($LASTEXITCODE) { throw "Migration failed" }
& $python -m app.security.demo
if ($LASTEXITCODE) { throw "Seed failed" }
& $python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
