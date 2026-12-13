@echo off
setlocal EnableExtensions
set "ROOT=%~dp0"
set "JAVA=%ROOT%runtime\bin\java.exe"
set "SERVER=%ROOT%server"
set "CLIENT=%ROOT%client\CA.exe"
set "LOGDIR=%ROOT%logs"
set "SERVERLOG=%LOGDIR%\winlator-server.log"

title PopTag Winlator Launcher
if not exist "%LOGDIR%" mkdir "%LOGDIR%"

echo ================================================
echo PopTag - Winlator diagnostic launcher
echo ================================================
echo Root: %ROOT%
echo.

if not exist "%JAVA%" (
  echo [ERROR] Bundled Java runtime not found:
  echo         %JAVA%
  echo Put this BAT beside Start.cmd in the original game folder.
  pause
  exit /b 1
)
if not exist "%SERVER%\classes\bnbemu\MainKt.class" (
  echo [ERROR] Server classes not found:
  echo         %SERVER%\classes\bnbemu\MainKt.class
  echo This release package layout does not match this launcher.
  pause
  exit /b 1
)
if not exist "%CLIENT%" (
  echo [ERROR] Game client not found:
  echo         %CLIENT%
  pause
  exit /b 1
)
if not exist "%SERVER%\lib" (
  echo [ERROR] Server dependency folder not found: %SERVER%\lib
  pause
  exit /b 1
)

echo [1/4] Checking bundled Java...
"%JAVA%" -version
if errorlevel 1 (
  echo [ERROR] Java cannot run in this Winlator container.
  echo Check the container's Windows architecture and Box86/Box64 settings.
  pause
  exit /b 1
)

echo.
echo [2/4] Starting local server...
echo Server output: %SERVERLOG%
echo ==== Launch %DATE% %TIME% ====>>"%SERVERLOG%"
pushd "%SERVER%"
start "PopTag Server" /D "%SERVER%" "%JAVA%" -Djava.net.preferIPv4Stack=true -cp "classes;lib\*" bnbemu.MainKt 1>>"%SERVERLOG%" 2>>&1
popd

echo.
echo [3/4] Waiting up to 45 seconds for TCP port 3838...
set "READY=0"
for /L %%I in (1,1,45) do (
  netstat -ano -p tcp 2>nul | findstr /R /C:":3838 .*LISTENING" >nul
  if not errorlevel 1 (
    set "READY=1"
    goto SERVER_READY
  )
  timeout /t 1 /nobreak >nul 2>nul
)
:SERVER_READY
if "%READY%"=="1" (
  echo [OK] Server TCP port 3838 is listening.
) else (
  echo [WARNING] Port 3838 was not detected after 45 seconds.
  echo Check the server window and:
  echo %SERVERLOG%
  echo.
  choice /C YN /N /M "Launch the game client anyway? [Y/N] "
  if errorlevel 2 exit /b 2
)

echo.
echo [4/4] Starting original x86 Windows game client...
start "PopTag Client" /D "%ROOT%client" "%CLIENT%"

echo.
echo Launcher finished issuing the start commands.
echo If the game does not open, send these details:
echo 1. Winlator version and container preset
echo 2. Whether Java -version printed successfully
echo 3. The last 80 lines of %SERVERLOG%
echo 4. Whether a PopTag Client process/window appeared
echo.
pause
endlocal
