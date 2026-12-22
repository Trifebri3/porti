Write-Host "Menjalankan PortoPulse (Python FastAPI + React PWA)..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PSScriptRoot\backend'; .\.venv\Scripts\uvicorn main:app --reload --port 8000"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PSScriptRoot\frontend'; npm run dev"
Write-Host "Backend API  : http://localhost:8000/docs" -ForegroundColor Green
Write-Host "Frontend PWA : http://localhost:5173" -ForegroundColor Green
