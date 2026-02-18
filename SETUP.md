# Guia de Setup — Gestor de Filas Acompanhamento LM

Configuração do projeto em um novo computador ou ambiente.

---

## 1. Pré-requisitos

- **Windows 10/11** com PowerShell
- **Python 3.x** instalado e no PATH
- **OneDrive** sincronizado com a pasta `OneDrive - EDENRED`
- Pasta `Fichiers de Usuario Servicio Telemetria JBS - Dados Acompanhamento` sincronizada (contém `relatorioAcompanhamento.csv`)

```powershell
python --version   # deve retornar Python 3.x
```

---

## 2. Virtual Environment

### Automático (Recomendado)
```batch
setup_venv.bat
```

Cria `C:\.venv\gestor_filas` (fora do OneDrive) e instala: `pandas`, `numpy`, `openpyxl`, `nbconvert`, `ipykernel`.

### Manual
```powershell
python -m venv C:\.venv\gestor_filas
C:\.venv\gestor_filas\Scripts\python.exe -m pip install -r requirements.txt
```

---

## 3. Task Scheduler

### Automático (Recomendado)
```batch
setup_task_scheduler.bat
```

- **Não requer privilégios de administrador** (`-RunLevel Limited`)
- Todos os caminhos são dinâmicos (sem hardcode de usuário)
- Cria tarefa `GestorFilasAcompanhamento`: diariamente 08:00–18:00, a cada 1h
- Ação: `python.exe atualizador.py` → executa o notebook via `nbconvert`

### Manual (PowerShell)
```powershell
$projectDir = "C:\Users\$env:USERNAME\OneDrive - EDENRED\Gestor de Filas Acompanhamento LM"
$python     = "C:\.venv\gestor_filas\Scripts\python.exe"
$script     = Join-Path $projectDir "atualizador.py"

$action   = New-ScheduledTaskAction -Execute $python -Argument "`"$script`"" -WorkingDirectory $projectDir
$trigger  = New-ScheduledTaskTrigger -Daily -At '08:00'
$trigger.Repetition = (New-ScheduledTaskTrigger -Once -At '08:00' `
    -RepetitionInterval (New-TimeSpan -Hours 1) `
    -RepetitionDuration (New-TimeSpan -Hours 11)).Repetition
$settings  = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited

Register-ScheduledTask -TaskName "GestorFilasAcompanhamento" `
    -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Force
```

---

## 4. Verificar Configuração

```powershell
# Listar tarefa
Get-ScheduledTask -TaskName "GestorFilasAcompanhamento" | Select-Object TaskName, State

# Detalhes
Get-ScheduledTask -TaskName "GestorFilasAcompanhamento" | Get-ScheduledTaskInfo

# Executar manualmente (teste)
Start-ScheduledTask -TaskName "GestorFilasAcompanhamento"
```

---

## 5. Estrutura Após Setup

```
C:\.venv\gestor_filas\                      ← Virtual Environment (FORA do OneDrive)
    Scripts\python.exe

C:\Users\{SEU_USUARIO}\OneDrive - EDENRED\
    Gestor de Filas Acompanhamento LM\      ← Projeto (NO OneDrive)
        atualizador.py                      ← Executor (roda o notebook)
        gestor_filas_acompanhamento_LM.ipynb← Motor ETL principal
        main_lm.py                          ← Versão .py (referência)
        setup_venv.bat
        setup_task_scheduler.bat
        requirements.txt
        README.md / SETUP.md
```

---

## 6. Cenários Comuns

| Cenário | Comando |
|---------|---------|
| Reinstalar dependências | `C:\.venv\gestor_filas\Scripts\python.exe -m pip install -r requirements.txt` |
| Recriar venv | `setup_venv.bat` |
| Desabilitar tarefa | `Disable-ScheduledTask -TaskName "GestorFilasAcompanhamento"` |
| Habilitar tarefa | `Enable-ScheduledTask -TaskName "GestorFilasAcompanhamento"` |
| Deletar tarefa | `Unregister-ScheduledTask -TaskName "GestorFilasAcompanhamento" -Confirm:$false` |

---

## 7. Troubleshooting

| Erro | Solução |
|------|---------|
| Python não encontrado | Verifique `python --version`. Reinstale ou use caminho completo do venv. |
| relatorioAcompanhamento.csv não encontrado | Sincronize a pasta OneDrive/SharePoint. |
| Task não executa | `Get-ScheduledTask -TaskName "GestorFilasAcompanhamento" \| Select-Object State` — verifique se está `Ready`. |
| Notebook falha | Execute manualmente: `C:\.venv\gestor_filas\Scripts\python.exe atualizador.py` para ver o erro. |

---

<sub>Última versão refatorada por **Lucas Malessa** — Time de Dados · Entrega de Resultados<br>**Edenred Brasil** · 2026</sub>
