@echo off
REM ============================================================
REM  Setup Task Scheduler — Gestor de Filas Acompanhamento LM
REM  Cria tarefa diária (08:10–18:10, a cada 1 hora) SEM privilégios
REM  de administrador (-RunLevel Limited).
REM  Caminhos dinâmicos via %%USERPROFILE%% — sem hardcode.
REM ============================================================

setlocal enabledelayedexpansion

echo.
echo ========================================
echo  Task Scheduler — Gestor de Filas LM
echo ========================================
echo.

REM --- Caminhos dinâmicos (funciona em qualquer máquina) ---
set "PROJECT_PATH=%~dp0"
REM Remove barra final
if "%PROJECT_PATH:~-1%"=="\" set "PROJECT_PATH=%PROJECT_PATH:~0,-1%"

set "PYTHON_EXE=C:\.venv\gestor_filas\Scripts\pythonw.exe"
set "SCRIPT=%PROJECT_PATH%\atualizador.py"
set "TASK_NAME=GestorFilasAtualizador"

REM Validações
if not exist "%PYTHON_EXE%" (
    echo [ERRO] Python nao encontrado em: %PYTHON_EXE%
    echo        Execute setup_venv.bat primeiro.
    pause
    exit /b 1
)
if not exist "%SCRIPT%" (
    echo [ERRO] Script nao encontrado: %SCRIPT%
    pause
    exit /b 1
)

echo  Projeto : %PROJECT_PATH%
echo  Python  : %PYTHON_EXE%
echo  Script  : %SCRIPT%
echo.

REM [1/4] Remover tarefa anterior (versao de 30min)
echo [1/4] Removendo tarefa anterior (se existir)...
schtasks /delete /tn "GestorFilasAcompanhamento" /f >nul 2>&1
schtasks /delete /tn "%TASK_NAME%" /f >nul 2>&1

REM [2/4] Criar tarefa via schtasks (sem admin)
echo [2/4] Criando tarefa (A cada 30 min, 08h-19h)...
schtasks /create /tn "%TASK_NAME%" /tr "\"%PYTHON_EXE%\" \"%SCRIPT%\"" /sc daily /st 08:00 /du 11:00 /ri 30 /f

if errorlevel 1 (
    echo [ERRO] Falha ao criar a tarefa.
    pause
    exit /b 1
)

REM [3/4] Inicializar o Watchdog local agora!
echo [3/4] Iniciando o Watchdog imediatamente...
schtasks /run /tn "%TASK_NAME%" >nul 2>&1

REM [4/4] Verificar
echo [4/4] Verificando tarefa...
schtasks /query /tn "%TASK_NAME%" /v /fo list 2>nul | findstr /i "TaskName Status"

echo.
echo ========================================
echo  Tarefa criada com sucesso!
echo ========================================
echo.
echo  Nome      : %TASK_NAME%
echo  Acao      : Atualizar relatorios (Atualizador)
echo  Gatilho   : Diariamente as 08:00, repetindo a cada 30 min por 11h
echo  RunLevel  : Limited (sem admin)
echo  Diretorio : %PROJECT_PATH%
echo.
pause
