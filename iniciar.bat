@echo off
rem Arranca el simulador: levanta el servidor local y abre el navegador en http://127.0.0.1:8000. Windows.
rem Opciones (se pasan a app\servir.py): --puerto 8010, --sin-navegador, --con-simulado. Se cierra con Ctrl+C.
rem Si falla y se abrio con doble clic, la ventana espera una tecla para que se pueda leer el motivo.
setlocal
cd /d "%~dp0"
call :principal %*
set CODIGO=%errorlevel%
if "%CODIGO%"=="0" exit /b 0
echo.
echo El simulador se cerro con un error [codigo %CODIGO%]. El motivo esta en los mensajes de arriba.
echo %cmdcmdline% | findstr /i /c:"%~nx0" >nul
if not errorlevel 1 pause
exit /b %CODIGO%

:principal
if not exist .venv\Scripts\activate.bat (
  echo Falta el entorno. Ejecutar primero instalar.bat
  exit /b 1
)
call .venv\Scripts\activate.bat
python app\servir.py %*
exit /b %errorlevel%
