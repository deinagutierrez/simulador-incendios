@echo off
rem Instala el entorno (carpeta .venv) y comprueba que el clon funciona. Windows.
rem
rem El entorno usa siempre Python 3.14, la version con la que se verificaron los motores y las bibliotecas de
rem requirements.txt. Sirve cualquier Python 3 instalado, tambien uno mas nuevo (3.15, 3.16...):
rem   1. si el lanzador "py" tiene Python 3.14, se usa ese;
rem   2. si no, se baja Python 3.14 con uv (https://docs.astral.sh/uv/), sin permisos de administrador.
rem      uv se instala en .instalador\ con el Python que haya; el Python 3.14 queda en la carpeta de uv del usuario.
rem
rem Si se abre con doble clic, la ventana no se cierra sola: al final dice como termino y espera una tecla.
rem Este archivo se guarda con finales de linea de Windows (CRLF): con LF, cmd puede no encontrar las etiquetas.
setlocal
cd /d "%~dp0"
set VERSION=3.14
set UV_VERSION=0.13.7

call :principal
set CODIGO=%errorlevel%
echo.
if "%CODIGO%"=="0" (
  echo Instalacion terminada. Para abrir el simulador: iniciar.bat
) else (
  echo La instalacion NO termino bien [codigo %CODIGO%]. El motivo esta en los mensajes de arriba.
)
rem Abierto con doble clic (cmd /c "...instalar.bat"): se espera una tecla para que se pueda leer.
echo %cmdcmdline% | findstr /i /c:"%~nx0" >nul
if not errorlevel 1 pause
exit /b %CODIGO%

:principal
if not exist requirements.txt (
  echo No se encuentra requirements.txt en %CD%
  echo Si el simulador vino en un .zip, hay que extraerlo completo antes de ejecutar instalar.bat
  exit /b 1
)

rem Un .venv de otra version, o copiado de otra computadora, se rehace.
if exist .venv\Scripts\python.exe (
  .venv\Scripts\python.exe -c "import sys; sys.exit(0 if '%%d.%%d' %% sys.version_info[:2] == '%VERSION%' else 1)" 2>nul
  if errorlevel 1 (
    echo El entorno .venv no sirve en esta computadora o no es de Python %VERSION%; se rehace.
    rmdir /s /q .venv
  )
)

if exist .venv\Scripts\python.exe goto instalar

py -%VERSION% -c "pass" >nul 2>nul
if not errorlevel 1 (
  echo Se crea el entorno .venv con Python %VERSION%.
  py -%VERSION% -m venv .venv
  if errorlevel 1 exit /b 1
  goto instalar
)

rem Sin Python 3.14: se usa uv para bajarlo.
set UV=uv
where uv >nul 2>nul
if not errorlevel 1 goto con_uv
rem Se prueba ejecutar Python, no solo que exista: en Windows 10 y 11 hay un "python.exe" que no es Python,
rem sino un acceso a la tienda de Microsoft, y falla al usarlo.
set BASE=python
python -c "pass" >nul 2>nul
if not errorlevel 1 goto con_base
set BASE=py -3
py -3 -c "pass" >nul 2>nul
if not errorlevel 1 goto con_base
echo No se encontro Python en esta computadora.
echo Instalar cualquier Python 3 desde https://www.python.org/downloads/ marcando la casilla
echo "Add python.exe to PATH", y volver a ejecutar instalar.bat
exit /b 1

:con_base
echo No hay Python %VERSION% instalado: se instala uv %UV_VERSION% en .instalador\ para bajarlo.
if not exist .instalador\Scripts\uv.exe (
  %BASE% -m venv .instalador
  if errorlevel 1 exit /b 1
  .instalador\Scripts\python.exe -m pip install -q uv==%UV_VERSION%
  if errorlevel 1 exit /b 1
)
set UV=.instalador\Scripts\uv.exe

:con_uv
%UV% python install %VERSION%
if errorlevel 1 exit /b 1
%UV% venv --seed --python %VERSION% .venv
if errorlevel 1 exit /b 1

:instalar
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
python herramientas\probar.py
exit /b %errorlevel%
