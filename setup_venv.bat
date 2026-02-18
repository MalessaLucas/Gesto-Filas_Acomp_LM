@echo off
REM ============================================================
REM  Setup Virtual Environment — Gestor de Filas Acompanhamento LM
REM  Cria venv em C:\.venv\gestor_filas (fora do OneDrive).
REM  Instala: pandas, numpy, openpyxl, nbconvert, ipykernel
REM ============================================================

echo.
echo ========================================
echo  Virtual Environment — Gestor de Filas
echo ========================================
echo.

REM Verificar Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERRO] Python nao encontrado no PATH.
    pause
    exit /b 1
)

set "VENV_DIR=C:\.venv\gestor_filas"
set "PYTHON_EXE=%VENV_DIR%\Scripts\python.exe"

echo [1/4] Criando diretorio %VENV_DIR%...
if not exist "C:\.venv" mkdir "C:\.venv"

echo [2/4] Criando Virtual Environment...
python -m venv "%VENV_DIR%"
if errorlevel 1 (
    echo [ERRO] Falha ao criar o venv.
    pause
    exit /b 1
)

echo [3/4] Atualizando pip...
"%PYTHON_EXE%" -m pip install --upgrade pip --quiet

echo [4/4] Instalando dependencias...
cd /d "%~dp0"
"%PYTHON_EXE%" -m pip install -r requirements.txt --quiet

echo.
echo ========================================
echo  Setup concluido com sucesso!
echo ========================================
echo.
echo  venv    : %VENV_DIR%
echo  Python  : %PYTHON_EXE%
echo.
echo  Proximo passo: execute setup_task_scheduler.bat
echo.
pause
