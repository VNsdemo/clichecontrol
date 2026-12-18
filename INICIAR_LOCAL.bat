@echo off
setlocal

rem Bypasses the PowerShell execution policy for this launch only.
rem It does not change the user's or machine's execution policy.
powershell.exe -ExecutionPolicy Bypass -File "%~dp0INICIAR_LOCAL.ps1"
set "exitCode=%ERRORLEVEL%"

if not "%exitCode%"=="0" (
  echo.
  echo Cliche Control encerrou com erro. Consulte a mensagem acima.
  pause
)

exit /b %exitCode%
