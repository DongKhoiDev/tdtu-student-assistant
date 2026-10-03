# PowerShell Launcher cho TDTU Student Assistant
$OutputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "          TDTU STUDENT ASSISTANT - KHỞI ĐỘNG HỆ THỐNG" -ForegroundColor Green
Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host ""

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

# 0. Kiểm tra và khởi động Ollama nếu chưa chạy
Write-Host "[1/3] Đang kiểm tra dịch vụ Ollama..." -ForegroundColor Yellow
try {
    $resp = Invoke-WebRequest -Uri "http://localhost:11434/api/tags" -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
    Write-Host "      Ollama đã sẵn sàng." -ForegroundColor Green
} catch {
    Write-Host "      Ollama chưa chạy. Đang tự động khởi động Ollama chạy ngầm..." -ForegroundColor Cyan
    Start-Process ollama -ArgumentList "serve" -WindowStyle Minimized
    Start-Sleep -Seconds 4
}

# 1. Khởi động Backend trong cửa sổ PowerShell riêng
Write-Host "[2/3] Đang khởi động FastAPI Backend Server (cổng 8000)..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$ScriptDir'; python -m uvicorn src.backend.main:app --host 127.0.0.1 --port 8000 --reload"

# 2. Đợi 3 giây
Start-Sleep -Seconds 3

# 3. Khởi động Frontend trong cửa sổ PowerShell riêng
Write-Host "[3/3] Đang khởi động React Frontend Web (cổng 3000)..." -ForegroundColor Yellow
$FrontendDir = Join-Path $ScriptDir "frontend"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$FrontendDir'; npm run dev"

Write-Host ""
Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host " Hệ thống đã khởi động thành công!" -ForegroundColor Green
Write-Host " - Ollama LLM:       http://localhost:11434" -ForegroundColor White
Write-Host " - Backend API Docs: http://127.0.0.1:8000/docs" -ForegroundColor White
Write-Host " - Giao diện Web:    http://localhost:3000" -ForegroundColor White
Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Nhấn phím bất kỳ để đóng cửa sổ này (Backend và Frontend vẫn tiếp tục chạy)..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
