@echo off
setlocal DisableDelayedExpansion
REM HIPNO-LAB - iniciador Windows 10/11. Instala somente quando necessario.
chcp 65001 >nul
cd /d "%~dp0" || exit /b 1
title HIPNO-LAB
set "PY=.venv\Scripts\python.exe"
if exist "%PY%" goto conferir

:instalar
set "SISPY=py -3"
%SISPY% -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>nul
if not errorlevel 1 goto instalar_com_python
set "SISPY=python"
%SISPY% -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>nul
if not errorlevel 1 goto instalar_com_python
echo [ERRO] Python 3.10+ nao encontrado.
where winget >nul 2>nul
if errorlevel 1 goto python_manual
set "R="
set /p "R=Instalar o Python 3.12 agora pelo winget? [S/N] "
if /i "%R%"=="S" winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
echo Feche esta janela e abra o INICIAR.bat de novo.
goto falha

:python_manual
echo Instale em https://www.python.org/downloads/ e marque "Add Python to PATH".
goto falha

:instalar_com_python
%SISPY% instalar.py
if errorlevel 1 goto falha
goto verificar_instalacao

:conferir
"%PY%" instalar.py --verificar-inicio
if not errorlevel 1 goto abrir
"%PY%" instalar.py
if errorlevel 1 goto falha

:verificar_instalacao
if not exist "%PY%" goto falha
"%PY%" instalar.py --verificar-inicio
if errorlevel 1 goto falha

:abrir
echo Abrindo o HIPNO-LAB (janela propria do programa)...
if not exist "app\main.py" goto falha
if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" "%~dp0app\main.py"
    if errorlevel 1 goto falha
    exit /b 0
)
"%PY%" app\main.py
if errorlevel 1 goto falha
exit /b 0

:falha
echo [ERRO] Nao foi possivel iniciar. Confira as mensagens acima.
pause
exit /b 1
