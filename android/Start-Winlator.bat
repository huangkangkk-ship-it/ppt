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

for %%F in (binkw32.dll dbghelp.dll D3D9.dll DTM.dll DWK.dll ijl15.dll Mss32.dll NDA.dll nmco3.dll nmcogame.dll nmconew.dll d3dx9_30.dll) do call :CHECK_CLIENT_DLL %%F || goto FAIL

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
echo [3/4] Waiting up to 60 seconds for ALL required TCP and UDP server ports...
set "READY=0"
for /L %%I in (1,1,60) do (
  call :CHECK_SERVER_PORTS
  if not errorlevel 1 goto SERVER_READY
)
:SERVER_READY
if "%READY%"=="1" (
  echo [OK] Both required TCP ports are listening.
) else (
  echo [ERROR] Server did not open every required TCP and UDP port within 60 seconds.
  echo Check server output:
  echo "%SERVERLOG%"
  pause
  endlocal
  exit /b 2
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
for %%P in (3838 4848 4849 47611) do (
  netstat -ano -p tcp 2>nul | findstr /R /C:":%%P .*LISTENING" >nul
  if errorlevel 1 goto PORTS_NOT_READY
)
for %%P in (3839 4849 4151 4152 4153 4154 4155 4156 4157 4158 4159 4160) do (
  netstat -ano -p udp 2>nul | findstr /R /C:":%%P " >nul
  if errorlevel 1 goto PORTS_NOT_READY
)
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
