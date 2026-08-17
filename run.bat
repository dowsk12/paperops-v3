@echo off
setlocal
if not exist .venv\Scripts\python.exe (
  echo [ERRO] Ambiente virtual nao encontrado. Execute setup.bat primeiro.
  pause
  exit /b 1
)
call .venv\Scripts\activate.bat
python backend\app.py
pause
