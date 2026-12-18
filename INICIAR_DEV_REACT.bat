@echo off
setlocal
cd /d "%~dp0frontend-react"
if not exist package.json (
  echo [ERRO] frontend-react/package.json nao encontrado.
  pause
  exit /b 1
)
echo Iniciando Vite em http://127.0.0.1:5174
npm run dev
