@echo off
setlocal
set "ROOT=%~dp0"

if not exist "%ROOT%runtime\bin\java.exe" (
  echo ERROR: bundled Java runtime not found.
  pause
  exit /b 1
)
if not exist "%ROOT%server\classes\bnbemu\MainKt.class" (
  echo ERROR: server classes not found.
  pause
  exit /b 1
)
if not exist "%ROOT%client\CA.exe" (
  echo ERROR: game client not found.
  pause
  exit /b 1
)

if not exist "%ROOT%logs" mkdir "%ROOT%logs"

echo Starting local PopTag server...
pushd "%ROOT%server"
start "PopTag Server" /D "%ROOT%server" "%ROOT%runtime\bin\java.exe" -cp "%ROOT%server\classes;%ROOT%server\lib\*" bnbemu.MainKt
popd

echo Waiting 15 seconds for the local server...
timeout /t 15 /nobreak >nul

echo Starting original game client...
start "PopTag Client" /D "%ROOT%client" "%ROOT%client\CA.exe"

echo.
echo Launcher commands sent. If the client does not open, check the PopTag Server window for errors.
endlocal
