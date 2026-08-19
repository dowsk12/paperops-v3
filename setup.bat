@echo off
setlocal
echo ============================================
echo PaperOps - Setup Windows
echo ============================================
python --version >nul 2>&1
if errorlevel 1 (
  echo [ERRO] Python 3.11+ nao encontrado.
  pause
  exit /b 1
)

if not exist .venv (
  python -m venv .venv
)

call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt

if not exist .env (
  copy .env.example .env >nul
  echo [OK] .env criado. Altere JWT_SECRET_KEY e ADMIN_PASSWORD.
)

echo.
echo Setup concluido.
echo Execute run.bat para iniciar o PaperOps.
pause
