@echo off
REM ============================================================
REM  Setup Task Scheduler — Gestor de Filas Acompanhamento LM
REM  Cria tarefa diária (08h–18h, a cada 1 hora) SEM privilégios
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

set "PYTHON_EXE=C:\.venv\gestor_filas\Scripts\python.exe"
set "SCRIPT=%PROJECT_PATH%\atualizador.py"
set "TASK_NAME=GestorFilasAcompanhamento"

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

REM [1/3] Remover tarefa anterior
echo [1/3] Removendo tarefa anterior (se existir)...
schtasks /delete /tn "%TASK_NAME%" /f >nul 2>&1

REM [2/3] Criar tarefa via PowerShell (RunLevel Limited, sem admin)
echo [2/3] Criando tarefa (RunLevel Limited - sem admin)...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$action = New-ScheduledTaskAction -Execute '!PYTHON_EXE!' -Argument '\"!SCRIPT!\"' -WorkingDirectory '!PROJECT_PATH!'; $trigger = New-ScheduledTaskTrigger -Daily -At '08:00'; $trigger.Repetition = (New-ScheduledTaskTrigger -Once -At '08:00' -RepetitionInterval (New-TimeSpan -Hours 1) -RepetitionDuration (New-TimeSpan -Hours 11)).Repetition; $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 30); $principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited; Register-ScheduledTask -TaskName '!TASK_NAME!' -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Force"

if errorlevel 1 (
    echo [ERRO] Falha ao criar a tarefa.
    pause
    exit /b 1
)

REM [3/3] Verificar
echo [3/3] Verificando tarefa...
schtasks /query /tn "%TASK_NAME%" /v /fo list 2>nul | findstr /i "TaskName Status"

echo.
echo ========================================
echo  Tarefa criada com sucesso!
echo ========================================
echo.
echo  Nome      : %TASK_NAME%
echo  Acao      : Executar notebook via atualizador.py
echo  Frequencia: Diariamente 08:00-18:00, a cada 1 hora
echo  RunLevel  : Limited (sem admin)
echo  Diretorio : %PROJECT_PATH%
echo.
pause
