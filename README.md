# Gestor de Filas Acompanhamento LM

## 📋 Visão Geral do Negócio

Sistema automatizado de **gestão de filas de acompanhamento de manutenção veicular** para o cliente **LOCADORA VW/LM - TGM** (Código 223309) da **Edenred/Ticket Log**. O sistema processa protocolos de manutenção preventiva e corretiva, calcula SLAs por etapa, classifica prioridades e distribui os protocolos entre os agentes de acompanhamento de forma equitativa.

### Objetivo de Negócio
Garantir que cada veículo em manutenção seja acompanhado dentro dos prazos contratuais (SLA), distribuindo a carga de trabalho de forma equilibrada entre os analistas e priorizando protocolos críticos (atrasados, sem acompanhamento, fora do prazo).

### Contexto Operacional
- **Turno 1**: Antes das 12h00
- **Turno 2**: Após 12h00
- Feriados nacionais brasileiros são considerados no cálculo de prazos
- O sistema roda via **Task Scheduler** do Windows de hora em hora (08h–18h)

---

## 🏗️ Arquitetura do Projeto

```mermaid
flowchart TB
    subgraph FONTES["☁️ Fontes de Dados"]
        SP["OneDrive / SharePoint<br>Telemetria JBS"]
        DB["Databricks<br>(Data Warehouse D-1)"]
        XLS["Arquivos Locais<br>Excel / CSV"]
    end

    subgraph ETL["⚙️ Motor ETL — Python"]
        NB["gestor_filas_acompanhamento_LM.ipynb<br>(Notebook Jupyter)"]
        AT["atualizador.py<br>(executor — nbconvert)"]
    end

    subgraph SCHED["🕐 Automação"]
        TS["Task Scheduler<br>08h–18h · a cada 1h<br>RunLevel Limited"]
    end

    subgraph SAIDAS["📤 Saídas"]
        CSV1["protocolos_agente.csv"]
        CSV2["relacao_fila_ec_agente.csv"]
    end

    subgraph BI["📊 Power BI"]
        PBI["Painel de Gestão<br>de Filas"]
    end

    SP -- "relatorioAcompanhamento.csv<br>(atualiza a cada 1h)" --> NB
    XLS -- "bases_acompanhamento.xlsx<br>agentes_acompanhamento.xlsx<br>placas.csv" --> NB
    TS -- "python atualizador.py" --> AT
    AT -- "nbconvert --execute" --> NB
    NB --> CSV1 & CSV2
    CSV1 --> PBI
    DB -- "SQL: dim_veiculo<br>SQL: dim_clientes" --> PBI
```

### Fluxo de Dados Detalhado

```mermaid
flowchart TD
    A["🕐 Task Scheduler — a cada 1h"] --> B["atualizador.py"]
    B --> |"nbconvert --execute"| C["gestor_filas_acompanhamento_LM.ipynb"]

    C --> D{"Atualizar Contador Diário"}
    D --> E{Novo dia?}
    E -->|Sim| F["Zerar contador"]
    E -->|Não| G["Incrementar +1"]
    F --> G

    G --> H["📥 Importar Dados"]
    H --> H1["relatorioAcompanhamento.csv"]
    H --> H2["bases_acompanhamento.xlsx"]
    H --> H3["agentes_acompanhamento.xlsx"]
    H --> H4["placas.csv"]

    H1 & H2 & H3 & H4 --> I["🔧 Filtros Iniciais<br>Cliente 223309 · sem 'Orçamento em Aprovação'"]

    I --> J["🔗 Enriquecimento (Joins)<br>+ Fila · + Família Veículo · + Sublocado"]

    J --> K["📊 Colunas Calculadas<br>Etapa · SLA · tipo_solicitação · monta<br>Prazos · Status Acompanhamento"]

    K --> L["🎯 Filtros de Priorização<br>SLA ≥ Prazo | RECALL | BRF Prev > 4h"]

    L --> M{Contador == 1?}
    M -->|"1ª execução"| N["Função 1 — Round-Robin<br>Redistribui tudo"]
    M -->|"Execuções seguintes"| O["Função 2 — Incremental<br>Mantém vínculos + novos"]

    N & O --> P["📤 Exportar CSVs"]
    P --> Q["📊 Power BI"]
```

---

## 📂 Estrutura de Arquivos

```
Gestor de Filas Acompanhamento LM/
├── atualizador.py                          # Executor: roda o notebook via nbconvert
├── gestor_filas_acompanhamento_LM.ipynb    # Notebook Jupyter — motor ETL principal
├── main_lm.py                              # Versão .py do notebook (backup/referência)
├── README.md                               # Esta documentação
├── SETUP.md                                # Guia de instalação
├── requirements.txt                        # Dependências Python
├── setup_venv.bat                          # Criação do virtual environment
├── setup_task_scheduler.bat                # Registro da tarefa agendada
├── .env                                    # Variáveis de ambiente (não commitado)
├── .gitignore
├── arquivos_auxiliares/
│   ├── contador_atualizacoes.txt           # Contador diário (YYYY-MM-DD,N)
│   └── relacao_fila_ec_agente.csv          # Mapeamento Fila → Agente → EC
├── arquivos_gestao/
│   ├── bases_acompanhamento.xlsx           # Cadastro filas/IA2
│   ├── agentes_acompanhamento.xlsx         # Lista de agentes por fila
│   └── placas.csv                          # Família veículo (Databricks D-1)
└── arquivos_painel/
    └── protocolos_agente.csv               # Saída final → Power BI
```

| Arquivo | Função |
|---------|--------|
| **atualizador.py** | Executor leve: chama `nbconvert --execute` sobre o notebook. Substituiu o antigo watchdog. |
| **gestor_filas_acompanhamento_LM.ipynb** | Motor ETL principal. Processa dados, calcula SLAs, distribui protocolos e exporta CSVs. |
| **main_lm.py** | Versão `.py` exportada do notebook. Mantida como referência. |
| **protocolos_agente.csv** | Saída final consumida pelo Power BI. |
| **relacao_fila_ec_agente.csv** | Persistência do mapeamento agente↔estabelecimento entre execuções. |
| **contador_atualizacoes.txt** | `YYYY-MM-DD,N` — rastreia execuções diárias. |

---

## 📊 Modelagem no Power BI

```mermaid
erDiagram
    fato_protocolos ||--o{ dim_veiculo : "Placa"
    fato_protocolos ||--o{ dim_clientes : "Código Cliente"

    fato_protocolos {
        string Protocolo_BD PK
        string Placa FK
        int Codigo_Cliente FK
        int Codigo_Estabelecimento
        string Nome_Estabelecimento
        string Fila
        string Nome_Agente
        string Etapa_Atual
        string Status_Protocolo
        string tipo_solicitacao
        string classificacao_monta
        string familia_veiculo
        string Status_Proximo_Acompanhamento
        float SLA_No_Show
        float SLA_Diagnostico
        float SLA_Execucao
        float Prazo_No_Show
        float Prazo_Diagnostico
        float Prazo_Real_Execucao
        float Valor_OS
        date Data_Agendada
        date Data_Parada
        date Data_Primeiro_Envio_OS
        date Data_Aprovacao_OS
        date Proximo_Acompanhamento
        int Total_Acompanhamentos
        int Contagem_Atualizacoes_Dia
    }

    dim_veiculo {
        string LicensePlate PK
        string MaintenanceModelFamily
        string VehicleModel
        string VehicleYear
    }

    dim_clientes {
        int CodigoCliente PK
        string NomeCliente
        string Segmento
    }
```

### Tabelas e Origens

| Tabela Power BI | Origem | Tipo | Atualização |
|-----------------|--------|------|-------------|
| **fato_protocolos** | `protocolos_agente.csv` (Python) | Fato | A cada 1h |
| **dim_veiculo** | Databricks — `dim_veiculo` (SQL) | Dimensão | D-1 |
| **dim_clientes** | Databricks — `dim_clientes` (SQL) | Dimensão | D-1 |

> **Importante**: O `relatorioAcompanhamento.csv` **NÃO vem do Databricks**. Reside no OneDrive/SharePoint de Telemetria (atualiza a cada 1h com dados atuais). O Databricks possui apenas dados D-1.

---

## 📐 Lógicas de Cálculo — Medidas DAX

### Medidas Principais

| Medida | Fórmula DAX | Descrição |
|--------|-------------|-----------|
| **Total Protocolos** | `DISTINCTCOUNT(fato_protocolos[Protocolo (BD)])` | Contagem distinta de protocolos ativos na fila |
| **Protocolos por Fila** | `CALCULATE(DISTINCTCOUNT(fato_protocolos[Protocolo (BD)]), ALLEXCEPT(fato_protocolos, fato_protocolos[Fila]))` | Quebra por fila de atendimento |
| **Protocolos por Agente** | `CALCULATE(DISTINCTCOUNT(fato_protocolos[Protocolo (BD)]), ALLEXCEPT(fato_protocolos, fato_protocolos[Nome]))` | Carga de trabalho por agente |
| **SLA No Show Médio** | `AVERAGE(fato_protocolos[SLA No Show])` | Tempo médio (horas) na etapa No Show |
| **SLA Diagnóstico Médio** | `AVERAGE(fato_protocolos[SLA Diagnóstico])` | Tempo médio (horas) na etapa Diagnóstico |
| **SLA Execução Médio** | `AVERAGE(fato_protocolos[SLA Execução])` | Tempo médio (horas) na etapa Execução |
| **% Atrasados** | `DIVIDE(CALCULATE(DISTINCTCOUNT(...), fato_protocolos[Status Próximo Acompanhamento] IN {"Atrasado","Atraso >= 1 dia"}), [Total Protocolos])` | Percentual de protocolos com acompanhamento atrasado |
| **Valor Total OS** | `SUM(fato_protocolos[Valor OS])` | Soma dos valores das ordens de serviço |
| **Atualizações Hoje** | `MAX(fato_protocolos[contagem_atualizacoes_dia])` | Quantidade de vezes que o painel foi atualizado no dia |

### Colunas Calculadas (geradas pelo Python, carregadas como texto no CSV)
- `Etapa Atual` — No Show / Diagnóstico / Aprovação / Execução
- `tipo_solicitacao` — Preventiva / Corretiva
- `classificacao_monta` — alta / média / baixa monta
- `familia_veiculo` — Caminhão, Leve, Moto, Van etc.
- `Status Próximo Acompanhamento` — Atrasado, Sem Acompanhamento, Acompanhar no turno etc.
- SLAs e Prazos por etapa

---

## 📏 Regras de Negócio

### Etapas do Protocolo

```mermaid
stateDiagram-v2
    [*] --> NoShow : Data Parada = null
    NoShow --> Diagnostico : Veículo entrou na oficina
    Diagnostico --> Aprovacao : Orçamento enviado
    Aprovacao --> Execucao : OS aprovada
    Execucao --> [*] : Serviço concluído

    state NoShow {
        note right of NoShow : Veículo agendado mas<br>não deu entrada
    }
    state Diagnostico {
        note right of Diagnostico : Aguardando<br>orçamento da oficina
    }
    state Aprovacao {
        note right of Aprovacao : Orçamento enviado,<br>aguardando aprovação
    }
    state Execucao {
        note right of Execucao : Serviço aprovado,<br>em execução
    }
```

### Prazos por Etapa (horas)

| Etapa | Cliente | Prazo |
|-------|---------|-------|
| **No Show** | BRF, ICOMON | 2h |
| **No Show** | PROSEGUR, ENEL | 12h |
| **No Show** | Demais | 4h |
| **Diagnóstico** (Prev.) | BRF | 1h |
| **Diagnóstico** (Prev.) | COPASA, PROSEGUR | 2h |
| **Diagnóstico** (Prev.) | Demais | 2h |
| **Diagnóstico** (Corr.) | BRF, COPASA, PROSEGUR | 2h |
| **Diagnóstico** (Corr.) | Demais | 4h |
| **Execução** | Ver tabela Tempo Célula Técnica × Porte × Cliente | Variável |

### Classificação de Monta (Porte do Serviço)

| Família Veículo | Alta Monta (>) | Média Monta | Baixa Monta (≤) |
|----------------|----------------|-------------|-----------------|
| Caminhão Pesado | > R$ 35.000 | R$ 15.000–R$ 35.000 | ≤ R$ 15.000 |
| Caminhão | > R$ 15.000 | R$ 5.000–R$ 15.000 | ≤ R$ 5.000 |
| Pickup Pesada / Equipamento | > R$ 15.000 | R$ 5.000–R$ 15.000 | ≤ R$ 5.000 |
| Pickup Média | > R$ 10.000 | R$ 3.000–R$ 10.000 | ≤ R$ 3.000 |
| Pickup Leve | > R$ 7.000 | R$ 2.000–R$ 7.000 | ≤ R$ 2.000 |
| Van | > R$ 15.000 | R$ 5.000–R$ 15.000 | ≤ R$ 5.000 |
| Leve | > R$ 6.000 | R$ 1.500–R$ 6.000 | ≤ R$ 1.500 |
| Moto | > R$ 2.000 | R$ 600–R$ 2.000 | ≤ R$ 600 |

### Filtros de Priorização

Apenas protocolos que **precisam de ação imediata** entram no painel:

```
(No Show      AND SLA ≥ Prazo No Show)           OR
(Diagnóstico  AND SLA ≥ Prazo Diagnóstico)       OR
(Execução     AND SLA ≥ Prazo Real Execução)     OR
(Fila = RECALL)                                   OR
(BRF + Preventiva + SLA Diag.+Exec. > 4h)
```

Remove protocolos com `Próximo Acompanhamento ≥ amanhã`.

### Distribuição de Protocolos entre Agentes

| Execução | Função | Estratégia |
|----------|--------|------------|
| 1ª do dia (contador = 1) | `atualizar_dataframe()` | **Round-Robin** — redistribui 100% dos protocolos de forma circular por estabelecimento dentro de cada fila |
| 2ª em diante (contador > 1) | `funcao2()` | **Incremental** — mantém vínculos anteriores e atribui protocolos novos ao agente com menor carga |

---

## 📊 Páginas do Dashboard

### Página 1 — Visão Geral da Fila
Panorama consolidado de todos os protocolos ativos que precisam de ação.

| Visão | Tipo | Descrição |
|-------|------|-----------|
| Total de Protocolos | Card | Contagem distinta de protocolos na fila |
| Protocolos por Fila | Gráfico de barras | Distribuição por fila (ICOMON, BRF, RECALL etc.) |
| Protocolos por Etapa | Gráfico de barras / Donut | Quebra por No Show, Diagnóstico, Aprovação, Execução |
| Protocolos por Status de Acompanhamento | Tabela / Segmentação | Atrasado, Sem Acompanhamento, No Turno etc. |
| Atualizações Hoje | Card | Quantas vezes o painel foi atualizado no dia |

### Página 2 — Distribuição por Agente
Carga de trabalho dos analistas de acompanhamento.

| Visão | Tipo | Descrição |
|-------|------|-----------|
| Protocolos por Agente | Gráfico de barras | Carga de cada agente |
| Detalhamento por Agente × Fila | Matriz / Tabela | Cruzamento nome × fila com contagem |
| SLA Médio por Agente | Tabela | Média de SLA por etapa para cada agente |

### Página 3 — Análise de SLA
Detalhamento dos tempos de permanência por etapa.

| Visão | Tipo | Descrição |
|-------|------|-----------|
| SLA Médio por Etapa | Cards / Barras | No Show, Diagnóstico, Execução |
| % Protocolos Atrasados | Card / Gauge | Percentual fora do prazo |
| SLA por Família de Veículo | Tabela | Tempo médio segmentado por tipo de veículo |
| Valor Total OS por Monta | Gráfico | Distribuição financeira por porte do serviço |

### Página 4 — Detalhamento de Protocolos
Tabela interativa para consulta individual.

| Visão | Tipo | Descrição |
|-------|------|-----------|
| Tabela de Protocolos | Tabela detalhada | Protocolo, Placa, EC, Fila, Agente, Etapa, SLA, Status, Valor OS |
| Filtros | Segmentadores | Fila, Agente, Etapa, Status, IA2, Tipo Manutenção |

---

## 🚀 Execução e Automação

### Task Scheduler (Único Mecanismo — Recomendado)

| Propriedade | Valor |
|-------------|-------|
| **Nome** | `GestorFilasAcompanhamento` |
| **Frequência** | Diariamente 08:00–18:00, a cada 1h |
| **Ação** | `python.exe atualizador.py` → executa o notebook |
| **RunLevel** | **Limited** (sem privilégios de administrador) |
| **Diretório** | Dinâmico via `%~dp0` (sem hardcode de usuário) |

### Setup Rápido
```batch
setup_venv.bat                 # 1. Cria venv e instala dependências
setup_task_scheduler.bat       # 2. Registra tarefa (RunLevel Limited)
```

### Execuções Diárias
```
08:00 ► 09:00 ► 10:00 ► 11:00 ► 12:00 ► 13:00 ► 14:00 ► 15:00 ► 16:00 ► 17:00 ► 18:00
  1ª     2ª      3ª      4ª      5ª      6ª      7ª      8ª      9ª     10ª     11ª
```

---

## 📝 O que foi Removido / Refatorado

| Item | Status | Motivo |
|------|--------|--------|
| `watchdog` (atualizador.py antigo) | ❌ Removido | Obsoleto — Task Scheduler já dispara a cada 1h |
| `pyinstaller` + `.exe` + `build/` + `dist/` | ❌ Removido | Desnecessário — execução via `nbconvert` |
| Caminhos hardcoded `lmalessa` | ✅ Corrigido | Substituídos por `%~dp0`, `%USERPROFILE%`, `os.path.dirname(__file__)` |
| `-RunLevel Highest` | ✅ Corrigido | Substituído por `-RunLevel Limited` (sem admin) |
| Múltiplos executáveis | ✅ Simplificado | Um único mecanismo: `atualizador.py` → `nbconvert` → notebook |

---

<sub>Última versão refatorada por **Lucas Malessa** — Time de Dados · Entrega de Resultados<br>**Edenred Brasil** · 2026</sub>
