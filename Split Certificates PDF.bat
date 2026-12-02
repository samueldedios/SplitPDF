@echo off
REM ============================================================
REM  Split Certificates PDF - arrastra aqui el PDF (o varios)
REM  y se crea un PDF por participante, con nombres sin espacios
REM  ni guiones (Certificado_Juan_Perez.pdf).
REM ============================================================
setlocal EnableExtensions
chcp 65001 >nul 2>nul
title Split Certificates PDF
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "SCRIPT=%~dp0split_certificates_pdf.py"

if not exist "%SCRIPT%" (
    echo [ERROR] Falta el archivo "split_certificates_pdf.py" en esta carpeta.
    echo         Pon el .bat y el .py juntos y vuelve a intentarlo.
    goto :fin
)

if "%~1"=="" (
    echo No arrastraste ningun PDF: se abrira una ventana para elegirlo.
    echo.
)

set "PY="
where py >nul 2>nul && py -3 -c "import sys" >nul 2>nul && set "PY=py -3"
if not defined PY (
    where python >nul 2>nul && python -c "import sys" >nul 2>nul && set "PY=python"
)
if not defined PY (
    echo [ERROR] No se encontro Python 3.
    echo         Instalalo desde https://www.python.org/downloads/
    echo         y marca la casilla "Add Python to PATH".
    goto :fin
)

%PY% "%SCRIPT%" %*
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" (
    echo.
    echo [AVISO] Termino con errores ^(codigo %RC%^). Lee los mensajes de arriba.
)

:fin
echo.
pause
