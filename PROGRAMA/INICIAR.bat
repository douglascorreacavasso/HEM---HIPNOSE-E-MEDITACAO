@echo off
setlocal EnableDelayedExpansion
REM ============================================================
REM  HIPNO-LAB - iniciador do Windows 10/11 (duplo clique)
REM  Confere e instala o que faltar (instalar.py) e abre o programa.
REM  Linux e macOS: use iniciar.sh  (macOS: HIPNO-LAB.command)
REM ============================================================
chcp 65001 >nul
cd /d "%~dp0"
title HIPNO-LAB

set "PY=.venv\Scripts\python.exe"
if exist "%PY%" goto :conferir

set "SISPY=python"
where py >nul 2>nul && set "SISPY=py -3"
%SISPY% --version >nul 2>nul
if errorlevel 1 (
    echo [ERRO] Python 3.10+ nao encontrado.
    where winget >nul 2>nul
    if not errorlevel 1 (
        set /p "R=Instalar o Python 3.12 agora pelo winget? [S/N] "
        if /i "!R!"=="S" winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
        echo Feche esta janela e abra o INICIAR.bat de novo.
    ) else (
        echo Instale em https://www.python.org/downloads/  e marque "Add Python to PATH".
    )
    pause
    exit /b 1
)
%SISPY% instalar.py
if errorlevel 1 ( pause & exit /b 1 )
goto :abrir
echo.
echo Abrindo o HIPNO-LAB (janela propria do programa)...
REM pythonw = sem esta janela preta; erros vao para %LOCALAPPDATA%\HipnoLab\registro.txt
if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" "%~dp0app\main.py"
    exit /b 0
)
"%PY%" app\main.py
if errorlevel 1 (
    echo.
    echo [ERRO] O programa terminou com erro. Veja a mensagem acima.
    pause
)
