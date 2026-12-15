$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
$localPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (Test-Path -LiteralPath $localPython) {
    $backend = $localPython
    $frontend = $localPython
} else {
    $backend = "$HOME\anaconda3\envs\agentic_ai\python.exe"
    $frontend = "$HOME\anaconda3\python.exe"
}
if (!(Test-Path -LiteralPath $backend) -or !(Test-Path -LiteralPath $frontend)) {
    throw "Python environment missing. Follow the Windows installation steps in README.md."
}
if (!(Test-Path -LiteralPath "ml\artifacts\intent_ensemble_v2.joblib")) {
    throw "Missing trained classifier. Restore ml/artifacts/intent_ensemble_v2.joblib from the repository."
}
$server = $null
function Test-NeuroTutorReady {
    try {
        $health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/health" -TimeoutSec 2
        return $health.status -eq "ok"
    } catch { return $false }
}
try {
    if (-not (Test-NeuroTutorReady)) {
        Write-Host "Starting NeuroTutor API..."
        $server = Start-Process -FilePath $backend -ArgumentList "-m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000" -WorkingDirectory $PSScriptRoot -NoNewWindow -PassThru
        $deadline = (Get-Date).AddMinutes(2)
        while (-not (Test-NeuroTutorReady)) {
            if ($server.HasExited) { throw "Backend stopped. Check the error above." }
            if ((Get-Date) -gt $deadline) { throw "Backend startup timed out." }
            Start-Sleep -Seconds 1
        }
    }
    Write-Host "NeuroTutor: http://127.0.0.1:8501"
    & $frontend -m streamlit run frontend/app.py --server.address 127.0.0.1 --server.port 8501 --browser.gatherUsageStats false
} finally {
    if ($server -and -not $server.HasExited) { Stop-Process -Id $server.Id -ErrorAction SilentlyContinue }
}
