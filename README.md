# Gestor de Filas Acompanhamento LM

<div align="center">

**Sistema automatizado de gestão de filas de acompanhamento de manutenção veicular**
<br>Cliente **LOCADORA VW/LM - TGM** (Código 223309) · **Edenred / Ticket Log**

</div>

---

## 📋 1. Função de Negócio

O **Gestor de Filas** processa protocolos de manutenção (preventiva e corretiva) de veículos da frota do cliente 223309. O sistema:

1. **Lê** o relatório de acompanhamento atualizado a cada hora via SharePoint.
2. **Calcula** SLAs por etapa (No Show → Diagnóstico → Aprovação → Execução).
3. **Classifica** prioridades com base em tipo de manutenção, porte financeiro e prazos contratuais.
4. **Distribui** protocolos entre os agentes de acompanhamento de forma equitativa.
5. **Exporta** o CSV final que alimenta o dashboard Power BI via Power Automate.

### Objetivo

Garantir que cada veículo em manutenção seja acompanhado dentro dos prazos contratuais (SLA), distribuindo a carga de trabalho de forma equilibrada entre os analistas e priorizando protocolos críticos (atrasados, sem acompanhamento, fora do prazo).

### Contexto Operacional

| Item | Detalhe |
|------|---------|
| **Turno 1** | Antes das 12h00 |
| **Turno 2** | Após 12h00 |
| **Feriados** | Nacionais brasileiros (hardcoded para 2024–2025) |
| **Frequência** | Task Scheduler a cada 1h (08:10–18:10) |
| **Refresh BI** | Power Automate dispara ao detectar modificação no CSV |

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart LR
    A["🏢 Operação<br>Acompanhamento<br>Veicular"] --> B["📊 Dashboard<br>Power BI"]
    B --> C["👥 Agentes<br>distribuem<br>protocolos"]
    C --> D["📞 Acompanhamento<br>dentro do SLA"]
    D --> E["✅ Veículo<br>liberado"]

    style A fill:#1e3a5f,stroke:#4a90d9,color:#ffffff
    style B fill:#2d1b4e,stroke:#8b5cf6,color:#ffffff
    style C fill:#1a3c34,stroke:#10b981,color:#ffffff
    style D fill:#3b2f1a,stroke:#f59e0b,color:#ffffff
    style E fill:#1a3c1a,stroke:#22c55e,color:#ffffff
```

---

## 🏗️ 2. Arquitetura

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart TB
    subgraph FONTES["☁️ Fontes de Dados"]
        SP["📂 SharePoint<br>telemetria_jbs<br>relatorioAcompanhamento.csv"]
        XLS["📂 SharePoint<br>lucas_malessa<br>agentes_acompanhamento.xlsx<br>bases_acompanhamento.xlsx"]
        PLC["📂 Local<br>placas.csv<br>(Databricks D-1)"]
    end

    subgraph SCHED["🕐 Automação"]
        TS["⏰ Task Scheduler<br>08:10 – 18:10 · a cada 1h<br>WakeToRun habilitado"]
    end

    subgraph ETL["⚙️ Motor ETL — Python"]
        AT["atualizador.py<br>executor nbconvert"]
        NB["gestor_filas_*.ipynb<br>Notebook Jupyter"]
    end

    subgraph SAIDAS["📤 Saídas"]
        CSV1["protocolos_agente.csv"]
        CSV2["relacao_fila_ec_agente.csv"]
    end

    subgraph SYNC["☁️ Sincronização"]
        OD["OneDrive → SharePoint<br>~3 min"]
    end

    subgraph AUTO["⚡ Power Automate"]
        PA["Gatilho:<br>Quando arquivo é modificado<br>(protocolos_agente.csv)"]
    end

    subgraph BI["📊 Power BI Service"]
        PBI["Painel de Gestão<br>de Filas"]
    end

    SP --> NB
    XLS --> NB
    PLC --> NB
    TS --> AT
    AT -->|"nbconvert --execute"| NB
    NB --> CSV1 & CSV2
    CSV1 --> OD
    OD --> PA
    PA -->|"Refresh Semantic Model"| PBI

    style FONTES fill:#1e293b,stroke:#475569,color:#e2e8f0
    style SCHED fill:#1e293b,stroke:#475569,color:#e2e8f0
    style ETL fill:#1e293b,stroke:#475569,color:#e2e8f0
    style SAIDAS fill:#1e293b,stroke:#475569,color:#e2e8f0
    style SYNC fill:#1e293b,stroke:#475569,color:#e2e8f0
    style AUTO fill:#1e293b,stroke:#475569,color:#e2e8f0
    style BI fill:#1e293b,stroke:#475569,color:#e2e8f0
```

### Cadeia de Atualização (Cronologia)

```mermaid
%%{init: {'theme': 'dark'}}%%
sequenceDiagram
    participant F as 📂 Fonte Externa
    participant TS as ⏰ Task Scheduler
    participant PY as 🐍 Python/Notebook
    participant OD as ☁️ OneDrive
    participant PA as ⚡ Power Automate
    participant PBI as 📊 Power BI

    F->>F: HH:00 — relatorioAcompanhamento.csv atualizado
    Note over F: ~8 min para sincronizar via SharePoint

    TS->>PY: HH:10 — Dispara atualizador.py
    PY->>PY: nbconvert --execute notebook (~2 min)
    PY->>OD: HH:12 — Gera protocolos_agente.csv

    OD->>OD: Sincroniza para SharePoint (~3 min)
    OD->>PA: HH:15 — Arquivo modificado detectado
    PA->>PBI: Refresh do modelo semântico
    PBI->>PBI: Dashboard atualizado para usuários
```

---

## 📂 3. Estrutura de Arquivos

```
Gestor de Filas Acompanhamento LM/
├── atualizador.py                          # Executor: roda o notebook via nbconvert
├── gestor_filas_acompanhamento_LM.ipynb    # Notebook Jupyter — motor ETL principal
├── main_lm.py                              # Versão .py do notebook (backup/referência)
├── explorar_pbip.py                        # Script exploratório REGEX do modelo .pbip
├── README.md                               # Esta documentação
├── SETUP.md                                # Guia de instalação
├── requirements.txt                        # Dependências Python
├── setup_venv.bat                          # Criação do virtual environment
├── setup_task_scheduler.bat                # Registro da tarefa agendada
│
├── arquivos_auxiliares/
│   ├── contador_atualizacoes.txt           # Contador diário (YYYY-MM-DD,N)
│   └── relacao_fila_ec_agente.csv          # Mapeamento Fila → Agente → EC
│
├── arquivos_gestao/
│   ├── bases_acompanhamento.xlsx           # Cadastro filas/IA2
│   ├── agentes_acompanhamento.xlsx         # Lista de agentes por fila + acesso
│   └── placas.csv                          # Família veículo (Databricks D-1)
│
└── arquivos_painel/
    ├── protocolos_agente.csv               # Saída final → Power BI
    └── Gestor de Filas Acompanhamento - LM.SemanticModel/
        └── definition/                     # Modelo semântico .pbip (TMDL)
            ├── model.tmdl
            ├── relationships.tmdl
            ├── database.tmdl
            ├── tables/
            │   ├── protocolos_agentes.tmdl
            │   ├── protocolos_geral.tmdl
            │   ├── lista_colaboradores.tmdl
            │   ├── acesso_filas.tmdl
            │   ├── _medidas.tmdl
            │   └── LocalDateTable_*.tmdl   # 14 tabelas auto-date
            └── roles/
                ├── Admin.tmdl
                ├── Email.tmdl
                ├── Filas.tmdl
                └── Apenas Geral.tmdl
```

| Arquivo | Função |
|---------|--------|
| **atualizador.py** | Executor leve: chama `nbconvert --execute` sobre o notebook com timeout de 600s. |
| **gestor_filas_acompanhamento_LM.ipynb** | Motor ETL principal. Processa dados, calcula SLAs, distribui protocolos e exporta CSVs. |
| **main_lm.py** | Versão `.py` exportada do notebook. Mantida como referência e backup. |
| **explorar_pbip.py** | Script de análise REGEX que explora a arquitetura do modelo .pbip (TMDL). |
| **protocolos_agente.csv** | Saída final consumida pelo Power BI via SharePoint. |
| **relacao_fila_ec_agente.csv** | Persistência do mapeamento agente↔estabelecimento entre execuções. |
| **contador_atualizacoes.txt** | `YYYY-MM-DD,N` — rastreia quantas execuções ocorreram no dia. |

---

## 📊 4. Modelagem Power BI — Modelo Semântico

O modelo semântico é definido no formato **TMDL** (Tabular Model Definition Language) dentro do projeto `.pbip`. Contém **5 tabelas de usuário**, **6 medidas DAX**, **2 colunas calculadas**, **4 roles RLS** e **16 relacionamentos**.

### Diagrama de Relacionamentos

```mermaid
%%{init: {'theme': 'dark'}}%%
erDiagram
    protocolos_agentes ||--o{ lista_colaboradores : "chave_nome_fila"
    acesso_filas }o--o{ protocolos_agentes : "Fila (bidirecional M:N)"

    protocolos_agentes {
        string Protocolo_BD PK
        string Placa
        string Informacao_Adicional_2
        string Codigo_Cliente
        string Codigo_Estabelecimento
        string Nome_Estabelecimento
        string Fila
        string Nome
        string Etapa_Atual
        string Status_Protocolo
        string tipo_solicitacao
        string classificacao_monta
        string familia_veiculo
        string Status_Proximo_Acompanhamento
        double SLA_No_Show
        double SLA_Diagnostico
        double SLA_Execucao
        double Prazo_No_Show
        double Prazo_Diagnostico
        double Prazo_Real_Execucao
        currency Valor_OS
        datetime Data_Agendada
        datetime Data_da_Parada
        datetime Data_Primeiro_Envio_OS
        datetime Data_Aprovacao_OS
        datetime Proximo_Acompanhamento
        int Total_de_Acompanhamentos
        string chave_nome_fila
        string Ultimo_Acompanhamento
        date Data_Ultimo_Acompanhamento
        double _Tempo_na_etapa_atual_horas "CALCULADA"
        int _Dias_sem_acompanhamento "CALCULADA"
        double _Indice_Etapa_Atual
    }

    lista_colaboradores {
        string Nome
        string Fila
        string E_mail
        string Observacao
        string chave_nome_fila PK
    }

    acesso_filas {
        string Nome
        string E_mail
        string Fila
    }

    protocolos_geral {
        string Protocolo_BD PK
        string Placa
        string Codigo_Cliente
        string Informacao_Adicional_2
        string Status_Protocolo
        datetime Proximo_Acompanhamento
        datetime Data_da_Parada
        datetime Data_Aprovacao_OS
        double Valor_OS
        date Data_Ultimo_Acompanhamento
    }

    _medidas {
        measure Total_Protocolos
        measure Total_Estabelecimentos
        measure Total_Placas
        measure Mediana_Tempo_Etapa_Atual
        measure Geral_Total_Protocolos
        measure Geral_Total_Placas
    }
```

### Tabelas e Origens de Dados

| Tabela | Origem | URL SharePoint | Descrição |
|--------|--------|----------------|-----------|
| **protocolos_agentes** | `protocolos_agente.csv` | `lucas_malessa_edenred_com/.../protocolos_agente.csv` | Fila filtrada (saída do Python). 44 colunas + 2 calculadas. |
| **protocolos_geral** | `relatorioAcompanhamento.csv` | `telemetria_jbs_edenred_com/.../relatorioAcompanhamento.csv` | Dados brutos filtrados (Cód. Cliente = 223309). 31 colunas. |
| **lista_colaboradores** | `agentes_acompanhamento.xlsx` | `lucas_malessa_edenred_com/.../agentes_acompanhamento.xlsx` (sheet `lista_colaboradores`) | Cadastro de agentes/analistas. Cria `chave_nome_fila`. |
| **acesso_filas** | `agentes_acompanhamento.xlsx` | `lucas_malessa_edenred_com/.../agentes_acompanhamento.xlsx` (sheet `acesso_filas`) | Permissões de acesso por fila (usado no RLS). |
| **_medidas** | Tabela vazia (placeholder) | — | Contém apenas as 6 medidas DAX. |

### Relacionamentos

| De (Tabela.Coluna) | Para (Tabela.Coluna) | Tipo | Filtro |
|---------------------|----------------------|------|--------|
| `protocolos_agentes.chave_nome_fila` | `lista_colaboradores.chave_nome_fila` | Muitos → Um | Unidirecional |
| `acesso_filas.Fila` | `protocolos_agentes.Fila` | Muitos → Muitos | **Bidirecional** |
| + 14 `LocalDateTable` | auto-date | — | Colunas de data |

### Transformações Power Query (M)

**`protocolos_agentes`** — 24 etapas de transformação:
- Lê CSV via `Web.Contents()` (delimitador `;`, encoding UTF-8)
- Extrai `Número OS` e `Código Estabelecimento` antes do `.`
- Converte datas, valores monetários (`.` → `,`)
- Cria `chave_nome_fila = Nome & "_" & Fila`
- Extrai `Último Acompanhamento` e `Data Último Acompanhamento` do texto de Acompanhamentos
- Adiciona `_Indice Etapa Atual` (Execução=3, Diagnóstico=2, No Show=1)

**`protocolos_geral`** — 10 etapas de transformação:
- Lê CSV via `Web.Contents()` (delimitador `;`, encoding Windows-1252)
- Filtra `Código Cliente = "223309"`
- Remove colunas desnecessárias
- Extrai `Data Último Acompanhamento` de texto de Acompanhamentos

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart LR
    subgraph PQ["Power Query M — Cadeia de Transformação"]
        A["Web.Contents()<br>CSV SharePoint"] --> B["PromoteHeaders<br>Tipagem"]
        B --> C["Filtros<br>Cód. 223309"]
        C --> D["Extrair datas<br>de Acompanhamentos"]
        D --> E["chave_nome_fila<br>Índice Etapa"]
        E --> F["Tabela final<br>Import Mode"]
    end

    style PQ fill:#1e293b,stroke:#475569,color:#e2e8f0
    style A fill:#1e3a5f,stroke:#4a90d9,color:#ffffff
    style F fill:#1a3c1a,stroke:#22c55e,color:#ffffff
```

---

## 📐 5. Medidas DAX

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart TB
    subgraph FILAS["📁 Pasta: _Filas"]
        M1["Total Protocolos<br>DISTINCTCOUNT(Protocolo BD)"]
        M2["Total Estabelecimentos<br>DISTINCTCOUNT(Cód. EC)"]
        M3["Total Placas<br>DISTINCTCOUNT(Placa)"]
        M4["Mediana Tempo Etapa<br>MEDIAN excl. RECALL"]
    end
    subgraph GERAL["📁 Pasta: _Geral"]
        M5["Geral Total Protocolos<br>DISTINCTCOUNT(Protocolo BD)"]
        M6["Geral Total Placas<br>DISTINCTCOUNT(Placa)"]
    end

    style FILAS fill:#1e293b,stroke:#8b5cf6,color:#e2e8f0
    style GERAL fill:#1e293b,stroke:#f59e0b,color:#e2e8f0
```

| Medida | Pasta | DAX | Descrição |
|--------|-------|-----|-----------|
| **Total Protocolos** | `_Filas` | `DISTINCTCOUNT(protocolos_agentes[Protocolo (BD)])` | Protocolos únicos na fila filtrada |
| **Total Estabelecimentos** | `_Filas` | `DISTINCTCOUNT(protocolos_agentes[Código Estabelecimento])` | Oficinas/estabelecimentos únicos |
| **Total Placas** | `_Filas` | `DISTINCTCOUNT(protocolos_agentes[Placa])` | Veículos únicos na fila |
| **Mediana Tempo Etapa Atual** | `_Filas` | `CALCULATE(MEDIAN(protocolos_agentes[_Tempo na etapa atual horas]), FILTER(protocolos_agentes, protocolos_agentes[Fila] <> "RECALL"))` | Mediana de tempo na etapa (exclui RECALL) |
| **Geral Total Protocolos** | `_Geral` | `DISTINCTCOUNT(protocolos_geral[Protocolo (BD)])` | Total de protocolos na base completa |
| **Geral Total Placas** | `_Geral` | `DISTINCTCOUNT(protocolos_geral[Placa])` | Total de veículos na base completa |

### Colunas Calculadas DAX (no modelo)

| Coluna | Tabela | DAX |
|--------|--------|-----|
| `_Tempo na etapa atual horas` | `protocolos_agentes` | `SWITCH(TRUE(), [Etapa Atual] = "Diagnóstico", [SLA Diagnóstico], [Etapa Atual] = "Execução do serviço", [SLA Execução], [Etapa Atual] = "No Show", [SLA No Show])` |
| `_Dias sem acompanhamento` | `protocolos_agentes` | `IF([Total de Acompanhamentos] >= 1, DATEDIFF([Data Último Acompanhamento], TODAY(), DAY), BLANK())` |

### Roles de Segurança (RLS)

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart TD
    U["👤 Usuário logado<br>USERNAME()"] --> R{Qual Role?}

    R -->|Admin| A["🔓 Vê tudo<br>lista_colaboradores[chave] ≠ vazio"]
    R -->|Email| E["🔒 Seus protocolos<br>lista_colaboradores[E-mail] == USERNAME()"]
    R -->|Filas| F["🔒 Filas autorizadas<br>acesso_filas[E-mail] == USERNAME()"]
    R -->|Apenas Geral| G["🔒 Só visão geral<br>protocolos_geral[Protocolo] ≠ vazio"]

    style U fill:#2d1b4e,stroke:#8b5cf6,color:#ffffff
    style R fill:#1e293b,stroke:#475569,color:#e2e8f0
    style A fill:#1a3c1a,stroke:#22c55e,color:#ffffff
    style E fill:#1e3a5f,stroke:#4a90d9,color:#ffffff
    style F fill:#3b2f1a,stroke:#f59e0b,color:#ffffff
    style G fill:#3b1a1a,stroke:#ef4444,color:#ffffff
```

| Role | Filtro DAX | Descrição |
|------|-----------|-----------|
| **Admin** | `lista_colaboradores[chave_nome_fila] <> ""` | Vê todas as filas |
| **Email** | `lista_colaboradores[E-mail] == USERNAME()` | Vê apenas seus próprios protocolos |
| **Filas** | `acesso_filas[E-mail] == USERNAME()` | Vê apenas filas autorizadas |
| **Apenas Geral** | `protocolos_geral[Protocolo (BD)] <> ""` | Vê apenas a visão geral (sem dados de fila) |

---

## 🗄️ 6. Código SQL (Databricks)

A tabela `placas.csv` é exportada do **Databricks** com dados **D-1** (dia anterior). A consulta SQL utilizada:

```sql
-- dim_veiculo — exportada para placas.csv
SELECT
    LicensePlate,
    MaintenanceModelFamily
FROM dim_veiculo
WHERE ClientCode = '223309'
```

> **Nota**: O `relatorioAcompanhamento.csv` **NÃO** vem do Databricks. É gerado por um sistema externo e sincronizado via SharePoint (conta `telemetria_jbs`), com dados atualizados a cada hora.

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart LR
    DB["🗄️ Databricks<br>Data Warehouse"] -->|"SQL: dim_veiculo<br>D-1"| CSV["📄 placas.csv"]
    CSV --> PY["🐍 Python<br>Notebook"]
    PY -->|"merge on Placa = LicensePlate"| DF["DataFrame<br>+ MaintenanceModelFamily"]

    style DB fill:#2d1b4e,stroke:#8b5cf6,color:#ffffff
    style CSV fill:#1e3a5f,stroke:#4a90d9,color:#ffffff
    style PY fill:#1a3c34,stroke:#10b981,color:#ffffff
    style DF fill:#3b2f1a,stroke:#f59e0b,color:#ffffff
```

---

## 🐍 7. Python e Notebook

### Como funciona

O notebook `gestor_filas_acompanhamento_LM.ipynb` é o **motor ETL principal**. Ele é executado pelo `atualizador.py` via `nbconvert`:

```python
# atualizador.py (simplificado)
subprocess.run([
    sys.executable, '-m', 'nbconvert',
    '--to', 'notebook',
    '--execute', '--inplace',
    '--ExecutePreprocessor.timeout=600',
    'gestor_filas_acompanhamento_LM.ipynb'
])
```

### Fluxo do Notebook

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart TD
    A["⏰ Task Scheduler<br>dispara a cada 1h"] --> B["atualizador.py"]
    B -->|"nbconvert --execute"| C["gestor_filas_*.ipynb"]

    C --> D{"📋 Atualizar<br>Contador Diário"}
    D --> E{Novo dia?}
    E -->|Sim| F["Zerar contador"]
    E -->|Não| G["Incrementar +1"]
    F --> G

    G --> H["📥 Importar Dados"]
    H --> H1["relatorioAcompanhamento.csv"]
    H --> H2["bases_acompanhamento.xlsx"]
    H --> H3["agentes_acompanhamento.xlsx"]
    H --> H4["placas.csv"]

    H1 & H2 & H3 & H4 --> I["🔧 Filtros Iniciais<br>Cliente 223309 · sem Orçamento em Aprovação · Fila ≠ null"]

    I --> J["🔗 Enriquecimento (Joins)<br>+ Fila · + Família Veículo · + Sublocado"]

    J --> K["📊 Colunas Calculadas<br>Etapa Atual · SLAs · tipo_solicitação · monta<br>Prazos · Status Acompanhamento"]

    K --> L["🎯 Filtros de Priorização<br>SLA ≥ Prazo | RECALL | BRF Prev > 4h<br>Próximo Acomp. ≤ hora_atual"]

    L --> M{Contador == 1?}
    M -->|"1ª execução"| N["Função 1 — Round-Robin<br>Redistribui tudo"]
    M -->|"Execuções seguintes"| O["Função 2 — Incremental<br>Mantém vínculos + novos"]

    N & O --> P["📤 Exportar CSVs"]
    P --> Q1["protocolos_agente.csv"]
    P --> Q2["relacao_fila_ec_agente.csv"]

    style A fill:#3b2f1a,stroke:#f59e0b,color:#ffffff
    style C fill:#1e3a5f,stroke:#4a90d9,color:#ffffff
    style M fill:#2d1b4e,stroke:#8b5cf6,color:#ffffff
    style N fill:#1a3c34,stroke:#10b981,color:#ffffff
    style O fill:#1a3c34,stroke:#10b981,color:#ffffff
    style Q1 fill:#1a3c1a,stroke:#22c55e,color:#ffffff
    style Q2 fill:#1a3c1a,stroke:#22c55e,color:#ffffff
```

### Regras de Negócio

#### Etapas do Protocolo

```mermaid
%%{init: {'theme': 'dark'}}%%
stateDiagram-v2
    [*] --> NoShow : Data Parada = null
    NoShow --> Diagnostico : Veículo entrou na oficina
    Diagnostico --> Aprovacao : Orçamento enviado
    Aprovacao --> Execucao : OS aprovada
    Execucao --> [*] : Serviço concluído
```

#### Prazos por Etapa (horas)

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
| **Execução** | Conforme Tempo Célula Técnica × Porte × Cliente | Variável |

#### Classificação de Monta (Porte do Serviço)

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

#### Prazos de Execução — Tempo Célula Técnica (horas)

| Família | Alta Monta | Média Monta | Baixa Monta | Preventiva |
|---------|-----------|-------------|-------------|------------|
| Caminhão | 40 | 24 | 8 | 10 |
| Caminhão Pesado | 56 | 32 | 12 | 11 |
| Leve | 30 | 17 | 4 | 2.2 |
| Moto | 15 | 9 | 3 | 1.5 |
| Pickup Leve | 30 | 20 | 4 | 2.4 |
| Pickup Média | 35 | 22 | 6 | 2.8 |
| Pickup Pesada / Equipamento | 38 | 23 | 8 | 2.9 |
| Van | 38 | 22 | 8 | 3.7 |

#### Filtros de Priorização

Apenas protocolos que **precisam de ação imediata** entram no painel:

```
(No Show      AND SLA ≥ Prazo No Show)           OR
(Diagnóstico  AND SLA ≥ Prazo Diagnóstico)       OR
(Execução     AND SLA ≥ Prazo Real Execução)     OR
(Fila = RECALL)                                   OR
(BRF + Preventiva + SLA Diag.+Exec. > 4h)
```

Remove protocolos com `Próximo Acompanhamento > hora_atual` (já acompanhados com retorno futuro).

#### Distribuição de Protocolos entre Agentes

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart TD
    A{Contador == 1?} -->|"1ª execução"| B["Função 1 — Round-Robin"]
    A -->|"2ª em diante"| C["Função 2 — Incremental"]

    B --> B1["Agrupa ECs por Fila"]
    B1 --> B2["Lista agentes por Fila"]
    B2 --> B3["Atribui agente circular<br>i % num_agentes"]
    B3 --> B4["Exporta + salva relação"]

    C --> C1["Lê relacao_fila_ec_agente.csv"]
    C1 --> C2["Merge: traz Nome do agente"]
    C2 --> C3["Filtra protocolos sem agente"]
    C3 --> C4["Distribui para agente<br>com menor carga"]
    C4 --> C5["Concatena + Exporta"]

    style A fill:#2d1b4e,stroke:#8b5cf6,color:#ffffff
    style B fill:#1a3c34,stroke:#10b981,color:#ffffff
    style C fill:#1e3a5f,stroke:#4a90d9,color:#ffffff
```

| Execução | Função | Estratégia |
|----------|--------|------------|
| 1ª do dia (contador = 1) | `atualizar_dataframe()` | **Round-Robin** — redistribui 100% dos protocolos de forma circular por estabelecimento dentro de cada fila |
| 2ª em diante (contador > 1) | `funcao2()` | **Incremental** — mantém vínculos anteriores e atribui protocolos novos ao agente com menor carga |

---

## ⚡ 8. Fluxo do Power Automate

O refresh do modelo semântico no Power BI Service é **reativo**, não agendado. O Power Automate usa um gatilho baseado em evento:

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart LR
    A["📄 protocolos_agente.csv<br>modificado no SharePoint"] --> B["⚡ Power Automate<br>Gatilho: Quando arquivo<br>é modificado"]
    B --> C["🔄 Ação: Refresh<br>Semantic Model<br>Power BI Service"]
    C --> D["📊 Dashboard<br>atualizado"]

    style A fill:#1e3a5f,stroke:#4a90d9,color:#ffffff
    style B fill:#3b2f1a,stroke:#f59e0b,color:#ffffff
    style C fill:#2d1b4e,stroke:#8b5cf6,color:#ffffff
    style D fill:#1a3c1a,stroke:#22c55e,color:#ffffff
```

| Propriedade | Valor |
|-------------|-------|
| **Gatilho** | "Quando um arquivo é modificado" (SharePoint) |
| **Arquivo monitorado** | `protocolos_agente.csv` |
| **Ação** | Refresh do modelo semântico Power BI |
| **Polling** | Standard: ~3-5 min / Premium: ~1-3 min |
| **Vantagem** | O refresh só ocorre quando há dados novos (sem refresh desnecessário) |

### Cadeia completa de eventos por hora

```
HH:00  │ relatorioAcompanhamento.csv atualizado (fonte externa)
       │ ~8 min para sincronizar via SharePoint/OneDrive
HH:10  │ Task Scheduler acorda PC (WakeToRun) e dispara atualizador.py
       │ Notebook executa (~2 min)
HH:12  │ protocolos_agente.csv gerado localmente
       │ OneDrive sincroniza para SharePoint (~3 min)
HH:15  │ Power Automate detecta modificação no arquivo
       │ Dispara refresh do modelo semântico
HH:17  │ Dashboard Power BI atualizado para os usuários
```

---

## 🚀 9. Execução e Automação

### Task Scheduler

| Propriedade | Valor |
|-------------|-------|
| **Nome** | `GestorFilasAcompanhamento` |
| **Frequência** | Diariamente 08:10–18:10, a cada 1h |
| **Ação** | `python.exe atualizador.py` → executa o notebook |
| **RunLevel** | **Limited** (sem admin) |
| **WakeToRun** | ✅ Habilitado (acorda PC do standby) |
| **StartWhenAvailable** | ✅ Habilitado (executa se perdeu horário) |
| **ExecutionTimeLimit** | 30 min |
| **Diretório** | Dinâmico via `%~dp0` (sem hardcode) |

### Setup Rápido

```batch
setup_venv.bat                 # 1. Cria venv e instala dependências
setup_task_scheduler.bat       # 2. Registra tarefa (RunLevel Limited + WakeToRun)
```

### Execuções Diárias

```
08:10 ► 09:10 ► 10:10 ► 11:10 ► 12:10 ► 13:10 ► 14:10 ► 15:10 ► 16:10 ► 17:10 ► 18:10
  1ª     2ª      3ª      4ª      5ª      6ª      7ª      8ª      9ª     10ª     11ª
```

---

## 🔧 10. Modificações Recentes (Fev/2026)

### Bug Fix — Filtro "Próximo Acompanhamento"

| Item | Antes | Depois |
|------|-------|--------|
| **Comparação** | `Próximo Acompanhamento >= amanhã (00:00)` | `Próximo Acompanhamento > hora_atual` |
| **Problema** | Protocolos acompanhados **hoje** com retorno mais tarde **hoje** permaneciam na fila | Protocolos com retorno no futuro são corretamente removidos |
| **Arquivos** | `main_lm.py` + `gestor_filas_acompanhamento_LM.ipynb` | Ambos corrigidos |

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart LR
    subgraph ANTES["❌ Antes"]
        A1["amanhã = datetime.now() + 1 dia"]
        A2["acomp_amanha = df onde<br>Próx. Acomp. >= amanhã 00:00"]
        A1 --> A2
    end
    subgraph DEPOIS["✅ Depois"]
        B1["hora_atual = pd.Timestamp.now()"]
        B2["acomp_futuro = df onde<br>Próx. Acomp. > hora_atual"]
        B1 --> B2
    end

    style ANTES fill:#3b1a1a,stroke:#ef4444,color:#ffffff
    style DEPOIS fill:#1a3c1a,stroke:#22c55e,color:#ffffff
```

### Ajuste de Timing — Task Scheduler

| Item | Antes | Depois |
|------|-------|--------|
| **Horário** | 08:00–18:00 (HH:00) | 08:10–18:10 (HH:10) |
| **Problema** | Notebook rodava **antes** do CSV fonte estar sincronizado (~8 min delay) | Execução alinhada com sincronização |

### Habilitação WakeToRun

| Item | Antes | Depois |
|------|-------|--------|
| **WakeToRun** | `False` | `True` |
| **Problema** | PC em standby não acordava → tarefa executava atrasada (~30 min) | PC acorda automaticamente |

### Caminho do relatorioAcompanhamento.csv

| Item | Antes | Depois |
|------|-------|--------|
| **Método** | Função `buscar_relatorio_acompanhamento()` com busca dinâmica em subpastas | Caminho direto |
| **Caminho** | Percorria subpastas do OneDrive | `C:/Users/lmalessa/OneDrive - EDENRED/Dados Acompanhamento/relatorioAcompanhamento.csv` |

### Script Exploratório .pbip

Criado `explorar_pbip.py` — script REGEX que analisa automaticamente a arquitetura completa do modelo `.pbip`, incluindo: tabelas, colunas, relacionamentos, medidas DAX, roles RLS, código M/Power Query, e diagnóstico de dados específicos.

```mermaid
%%{init: {'theme': 'dark'}}%%
gitgraph
    commit id: "Filtro Prox. Acomp." tag: "bugfix"
    commit id: "Task Scheduler HH:10" tag: "timing"
    commit id: "WakeToRun habilitado" tag: "standby"
    commit id: "Caminho CSV direto" tag: "path"
    commit id: "explorar_pbip.py" tag: "tooling"
    commit id: "README.md atualizado" tag: "docs"
```

---

## 📝 11. Itens Removidos / Refatorados

| Item | Status | Motivo |
|------|--------|--------|
| `watchdog` (atualizador.py antigo) | ❌ Removido | Obsoleto — Task Scheduler já dispara a cada 1h |
| `pyinstaller` + `.exe` + `build/` + `dist/` | ❌ Removido | Desnecessário — execução via `nbconvert` |
| Caminhos hardcoded diversos | ✅ Corrigido | Substituídos por caminhos dinâmicos onde possível |
| `-RunLevel Highest` | ✅ Corrigido | Substituído por `-RunLevel Limited` (sem admin) |
| Múltiplos executáveis | ✅ Simplificado | Um único mecanismo: `atualizador.py` → `nbconvert` → notebook |
| Filtro `amanhã 00:00` | ✅ Corrigido | Substituído por `hora_atual` para filtro correto |
| Task timing `HH:00` | ✅ Corrigido | Alterado para `HH:10` |
| `WakeToRun: False` | ✅ Corrigido | Habilitado para evitar atrasos |
| `buscar_relatorio_acompanhamento()` | ✅ Simplificado | Caminho direto |

---

<sub>Última atualização por **Lucas Malessa** — Time de Dados · Entrega de Resultados<br>**Edenred Brasil** · Fevereiro 2026</sub>
