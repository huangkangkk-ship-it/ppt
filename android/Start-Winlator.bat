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
echo This launcher expects the complete upstream 7z package.
echo Copy this BAT into the package root beside Start.cmd.
echo.

if not exist "%JAVA%" (
  echo [ERROR] Bundled Java runtime not found: "%JAVA%"
  goto FAIL
)
if not exist "%SERVER%\classes\bnbemu\MainKt.class" (
  echo [ERROR] Server classes not found:
  echo         "%SERVER%\classes\bnbemu\MainKt.class"
  goto FAIL
)
if not exist "%SERVER%\lib\*" (
  echo [ERROR] Server dependency JARs not found in "%SERVER%\lib"
  goto FAIL
)
if not exist "%CLIENT%" (
  echo [ERROR] Game client not found: "%CLIENT%"
  goto FAIL
)

call :CHECK_CLIENT_DLL binkw32.dll || goto FAIL
call :CHECK_CLIENT_DLL nmco3.dll || goto FAIL
call :CHECK_CLIENT_DLL DWK.dll || goto FAIL
call :CHECK_CLIENT_DLL Mss32.dll || goto FAIL
call :CHECK_CLIENT_DLL ijl15.dll || goto FAIL
call :CHECK_CLIENT_DLL D3D9.dll || goto FAIL
call :CHECK_CLIENT_DLL d3dx9_30.dll || goto FAIL

echo [1/4] Checking bundled Windows Java runtime...
"%JAVA%" -version
if errorlevel 1 (
  echo [ERROR] The bundled x64 Windows Java runtime cannot run here.
  echo This package uses x64 Java plus a 32-bit x86 game client.
  echo Check Winlator Box64 and x86/WoW64 compatibility settings.
  goto FAIL
)

echo.
echo [2/4] Starting local game server...
echo ==== Launch %DATE% %TIME% ====>>"%SERVERLOG%"
pushd "%SERVER%"
start "PopTag Server" /D "%SERVER%" "%JAVA%" -Djava.net.preferIPv4Stack=true -cp "classes;lib\*" bnbemu.MainKt >>"%SERVERLOG%" 2>&1
popd

if /I "%~1"=="/serveronly" (
  echo [OK] Server process launch command issued; caller will verify listening ports.
  endlocal
  exit /b 0
)

echo.
echo [3/4] Waiting up to 60 seconds for BOTH server TCP ports 3838 and 47611...
set "READY=0"
for /L %%I in (1,1,60) do (
  call :CHECK_SERVER_PORTS
  if not errorlevel 1 goto SERVER_READY
)
:SERVER_READY
if "%READY%"=="1" (
  echo [OK] Both required TCP ports are listening.
) else (
  echo [ERROR] Server did not open both required ports within 60 seconds.
  echo Check server output:
  echo "%SERVERLOG%"
  echo.
  choice /C YN /N /M "Try launching the game client anyway? [Y/N] "
  if errorlevel 2 exit /b 2
)

echo.
echo [4/4] Starting original 32-bit Windows game client...
start "PopTag Client" /D "%ROOT%client" "%CLIENT%"

echo.
echo Start commands issued. This does NOT prove the client rendered or logged in.
echo If it fails, provide:
echo 1. Winlator version and container preset
echo 2. Output of the Java version check
echo 3. The last lines of "%SERVERLOG%"
echo 4. Whether a PopTag Client window appeared
echo.
pause
endlocal
exit /b 0

:CHECK_SERVER_PORTS
netstat -ano -p tcp 2>nul | findstr /R /C:":3838 .*LISTENING" >nul
if errorlevel 1 goto PORTS_NOT_READY
netstat -ano -p tcp 2>nul | findstr /R /C:":47611 .*LISTENING" >nul
if errorlevel 1 goto PORTS_NOT_READY
set "READY=1"
exit /b 0

:PORTS_NOT_READY
ping -n 2 127.0.0.1 >nul
exit /b 1

:FAIL
echo.
echo Launcher preflight failed. No game client was started.
if /I "%~1"=="/serveronly" exit /b 1
pause
endlocal
exit /b 1

:CHECK_CLIENT_DLL
if not exist "%ROOT%client\%~1" (
  echo [ERROR] Required client dependency is missing: "%ROOT%client\%~1"
  exit /b 1
)
exit /b 0
