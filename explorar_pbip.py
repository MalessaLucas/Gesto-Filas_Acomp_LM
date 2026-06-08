"""
explorar_pbip.py  —  Script exploratório do projeto Power BI (.pbip)
====================================================================
Analisa a arquitetura, modelagem, tabelas, medidas DAX, relacionamentos
e código M/Power Query do modelo semântico usando REGEX.

Também investiga a lógica Python (main_lm.py / notebook) para diagnosticar
por que protocolos acompanhados permanecem na fila do dashboard.

Uso:
    python explorar_pbip.py
"""

import os
import re
import json
import csv
from datetime import datetime
from pathlib import Path
from textwrap import indent

# ============================================================
# CAMINHOS
# ============================================================
BASE_DIR = Path(__file__).resolve().parent
SEMANTIC_MODEL_DIR = BASE_DIR / "arquivos_painel" / "Gestor de Filas Acompanhamento - LM.SemanticModel"
DEFINITION_DIR = SEMANTIC_MODEL_DIR / "definition"
TABLES_DIR = DEFINITION_DIR / "tables"
ROLES_DIR = DEFINITION_DIR / "roles"
PAINEL_DIR = BASE_DIR / "arquivos_painel"
ONEDRIVE = Path(os.environ.get("USERPROFILE", "~")) / "OneDrive - EDENRED"

# Arquivo-fonte principal
RELATORIO_ACOMPANHAMENTO = ONEDRIVE / "Dados Acompanhamento" / "relatorioAcompanhamento.csv"

# Arquivo gerado pelo notebook
PROTOCOLOS_AGENTE_CSV = PAINEL_DIR / "protocolos_agente.csv"


def separador(titulo: str):
    print(f"\n{'='*80}")
    print(f"  {titulo}")
    print(f"{'='*80}\n")


# ============================================================
# 1. ARQUITETURA GERAL DO PROJETO
# ============================================================
def explorar_arquitetura():
    separador("1. ARQUITETURA GERAL DO PROJETO .pbip")

    # model.tmdl — tabelas referenciadas e roles
    model_file = DEFINITION_DIR / "model.tmdl"
    if model_file.exists():
        conteudo = model_file.read_text(encoding="utf-8")

        # Tabelas referenciadas
        tabelas = re.findall(r"ref table (.+)", conteudo)
        roles = re.findall(r"ref role (.+)", conteudo)
        culture = re.findall(r"ref cultureInfo (.+)", conteudo)
        query_order = re.findall(r'PBI_QueryOrder\s*=\s*\[(.+?)\]', conteudo)

        print(f"  Cultura: {culture}")
        print(f"  Ordem de consulta: {query_order[0] if query_order else 'N/A'}")
        print(f"\n  Tabelas ({len(tabelas)}):")
        tabelas_usuario = [t for t in tabelas if not t.startswith("LocalDateTable") and not t.startswith("DateTableTemplate")]
        tabelas_data = [t for t in tabelas if t.startswith("LocalDateTable")]
        for t in tabelas_usuario:
            print(f"    ✦ {t}")
        print(f"    + {len(tabelas_data)} tabelas de data automáticas (LocalDateTable)")

        print(f"\n  Roles de segurança ({len(roles)}):")
        for r in roles:
            print(f"    🔒 {r}")
    else:
        print("  [ERRO] model.tmdl não encontrado!")


# ============================================================
# 2. RELACIONAMENTOS
# ============================================================
def explorar_relacionamentos():
    separador("2. RELACIONAMENTOS")

    rel_file = DEFINITION_DIR / "relationships.tmdl"
    if not rel_file.exists():
        print("  [ERRO] relationships.tmdl não encontrado!")
        return

    conteudo = rel_file.read_text(encoding="utf-8")

    # Extrair blocos de relacionamento
    blocos = re.split(r"\nrelationship ", conteudo)
    rels = []
    for bloco in blocos[1:]:  # pula o primeiro (antes do 1o match)
        uid = bloco.split("\n")[0].strip()
        from_col = re.search(r"fromColumn:\s*(.+)", bloco)
        to_col = re.search(r"toColumn:\s*(.+)", bloco)
        cross = re.search(r"crossFilteringBehavior:\s*(.+)", bloco)
        to_card = re.search(r"toCardinality:\s*(.+)", bloco)
        
        from_str = from_col.group(1).strip() if from_col else "?"
        to_str = to_col.group(1).strip() if to_col else "?"
        
        # Separar tabela e coluna
        from_table = from_str.split(".")[0].strip("'")
        to_table = to_str.split(".")[0].strip("'")
        
        is_data = "LocalDateTable" in to_table or "LocalDateTable" in from_table
        
        rels.append({
            "uid": uid,
            "from": from_str,
            "to": to_str,
            "from_table": from_table,
            "to_table": to_table,
            "cross": cross.group(1).strip() if cross else "singleDirection",
            "to_cardinality": to_card.group(1).strip() if to_card else "one",
            "is_date": is_data,
        })

    # Relacionamentos entre tabelas reais
    rels_reais = [r for r in rels if not r["is_date"]]
    rels_data = [r for r in rels if r["is_date"]]

    print(f"  Total de relacionamentos: {len(rels)}")
    print(f"  - Entre tabelas reais: {len(rels_reais)}")
    print(f"  - Com tabelas de data: {len(rels_data)}")

    print("\n  Relacionamentos entre tabelas reais:")
    for r in rels_reais:
        cross_label = " ⟺ BIDIRECIONAL" if r["cross"] == "bothDirections" else ""
        card_label = f" (N:N)" if r["to_cardinality"] == "many" else ""
        print(f"    {r['from']}  →  {r['to']}{cross_label}{card_label}")

    print("\n  Relacionamentos com tabelas de data:")
    for r in rels_data:
        print(f"    {r['from']}  →  (data)")


# ============================================================
# 3. TABELAS E COLUNAS
# ============================================================
def explorar_tabelas():
    separador("3. TABELAS, COLUNAS E FONTES DE DADOS (Power Query M)")

    if not TABLES_DIR.exists():
        print("  [ERRO] Pasta de tabelas não encontrada!")
        return

    for tmdl_file in sorted(TABLES_DIR.glob("*.tmdl")):
        nome_arquivo = tmdl_file.name
        # Pular tabelas de data automáticas
        if "LocalDateTable" in nome_arquivo or "DateTableTemplate" in nome_arquivo:
            continue

        conteudo = tmdl_file.read_text(encoding="utf-8")

        # Nome da tabela
        table_match = re.match(r"table\s+(.+)", conteudo)
        table_name = table_match.group(1).strip().strip("'") if table_match else nome_arquivo

        print(f"  ┌─── Tabela: {table_name}")
        print(f"  │    Arquivo: {nome_arquivo}")

        # Colunas (físicas e calculadas)
        # Colunas físicas: "column NomeColuna" sem "=" na mesma linha
        cols_fisicas = re.findall(r"\n\tcolumn '?([^'\n=]+)'?\s*\n", conteudo)
        # Colunas calculadas: "column NomeColuna ="
        cols_calculadas = re.findall(r"\n\tcolumn '?([^'\n]+)'?\s*=", conteudo)

        print(f"  │    Colunas físicas ({len(cols_fisicas)}):")
        for c in cols_fisicas:
            print(f"  │      - {c.strip()}")

        if cols_calculadas:
            print(f"  │    Colunas calculadas ({len(cols_calculadas)}):")
            for c in cols_calculadas:
                # Extrair a expressão DAX
                pattern = rf"column\s+'?{re.escape(c.strip())}'?\s*=\s*([\s\S]+?)(?=\n\t(?:column|measure|partition|annotation|$))"
                dax_match = re.search(pattern, conteudo)
                dax_expr = dax_match.group(1).strip() if dax_match else "?"
                # Limitar expressão
                dax_short = dax_expr[:120].replace("\n", " ").replace("\t", " ")
                if len(dax_expr) > 120:
                    dax_short += "..."
                print(f"  │      ★ {c.strip()} = {dax_short}")

        # Fonte de dados (partition ... source = ...)
        partition_match = re.search(r"partition .+ = m\s+mode: import\s+source\s*=\s*([\s\S]+?)(?=\n\t(?:annotation|changedProperty)|$)", conteudo)
        if partition_match:
            source_code = partition_match.group(1).strip()
            # Extrair URL de dados
            urls = re.findall(r'Web\.Contents\("([^"]+)"\)', source_code)
            csv_refs = re.findall(r'Csv\.Document\((.+?)\)', source_code)
            excel_refs = re.findall(r'Excel\.Workbook\((.+?)\)', source_code)
            
            print(f"  │")
            print(f"  │    📊 Fonte de dados (Power Query M):")
            if urls:
                for url in urls:
                    print(f"  │      URL: {url}")
            
            # Mostrar transformações importantes
            transforms = re.findall(r'#"([^"]+)"', source_code)
            if transforms:
                print(f"  │      Etapas de transformação ({len(transforms)}):")
                for t in transforms:
                    print(f"  │        → {t}")

        print(f"  └───\n")


# ============================================================
# 4. MEDIDAS DAX
# ============================================================
def explorar_medidas():
    separador("4. MEDIDAS DAX")

    if not TABLES_DIR.exists():
        return

    total_medidas = 0
    for tmdl_file in sorted(TABLES_DIR.glob("*.tmdl")):
        conteudo = tmdl_file.read_text(encoding="utf-8")

        # Encontrar medidas
        medidas = re.finditer(
            r"\tmeasure '([^']+)'\s*=\s*([\s\S]+?)(?=\n\t(?:measure|column|partition|annotation)\s|\n\t\tformatString|\n\t\tdisplayFolder|\n\t\tlineageTag)",
            conteudo
        )
        for m in medidas:
            total_medidas += 1
            nome = m.group(1)
            expressao = m.group(2).strip().replace("\t", "  ")
            folder_match = re.search(rf"measure '{re.escape(nome)}'[\s\S]+?displayFolder:\s*(.+)", conteudo)
            folder = folder_match.group(1).strip() if folder_match else ""
            
            print(f"  📐 {nome}")
            if folder:
                print(f"     Pasta: {folder}")
            print(f"     DAX:")
            for line in expressao.split("\n"):
                print(f"       {line.strip()}")
            print()

    print(f"  Total de medidas: {total_medidas}")


# ============================================================
# 5. ROLES (RLS)
# ============================================================
def explorar_roles():
    separador("5. ROLES DE SEGURANÇA (RLS)")

    if not ROLES_DIR.exists():
        print("  Sem roles definidas.")
        return

    for role_file in sorted(ROLES_DIR.glob("*.tmdl")):
        conteudo = role_file.read_text(encoding="utf-8")
        nome_match = re.match(r"role\s+'?([^'\n]+)'?", conteudo)
        nome = nome_match.group(1).strip() if nome_match else role_file.stem

        perm_match = re.search(r"modelPermission:\s*(.+)", conteudo)
        perm = perm_match.group(1).strip() if perm_match else "?"

        table_perms = re.findall(r"tablePermission\s+(\S+)\s*=?\s*(.*)", conteudo)

        print(f"  🔒 Role: {nome}")
        print(f"     Permissão: {perm}")
        for tp in table_perms:
            tabela = tp[0].strip()
            expr = tp[1].strip() if tp[1] else "(sem filtro)"
            print(f"     Filtro: {tabela} → {expr}")
        print()


# ============================================================
# 6. DIAGNÓSTICO: CASO FMO9H32
# ============================================================
def diagnosticar_fmo9h32():
    separador("6. DIAGNÓSTICO: CASO FMO9H32 (Protocolo 19957004)")

    # 6a. Dados no relatorioAcompanhamento.csv (fonte)
    print("  6a. Dados na FONTE (relatorioAcompanhamento.csv):")
    if RELATORIO_ACOMPANHAMENTO.exists():
        with open(RELATORIO_ACOMPANHAMENTO, encoding="latin1") as f:
            header = f.readline().strip().split(";")
            for line in f:
                cols = line.strip().split(";")
                if len(cols) > 2 and cols[2] == "FMO9H32":
                    dados_fonte = dict(zip(header, cols))
                    campos_chave = [
                        "Protocolo (BD)", "Placa", "Informação Adicional 2",
                        "Status do Protocolo", "Próximo Acompanhamento",
                        "Data da Parada", "Data Primeiro Envio da OS",
                        "Data Aprovação da OS",
                    ]
                    for campo in campos_chave:
                        print(f"      {campo}: {dados_fonte.get(campo, 'N/A')}")

                    # Extrair datas de acompanhamento
                    acomps_text = dados_fonte.get("Acompanhamentos", "")
                    datas_acomp = re.findall(r'\[ Data Cadastro:\s*(\d{2}/\d{2}/\d{2})', acomps_text)
                    print(f"\n      Datas de acompanhamento encontradas ({len(datas_acomp)}):")
                    for d in datas_acomp:
                        print(f"        - {d}")
                    break
            else:
                print("      [!] FMO9H32 NÃO encontrado na fonte!")
    else:
        print(f"      [ERRO] Arquivo não encontrado: {RELATORIO_ACOMPANHAMENTO}")

    # 6b. Dados no protocolos_agente.csv (saída do notebook)
    print("\n  6b. Dados na SAÍDA (protocolos_agente.csv):")
    if PROTOCOLOS_AGENTE_CSV.exists():
        mod_time = datetime.fromtimestamp(PROTOCOLOS_AGENTE_CSV.stat().st_mtime)
        print(f"      Última modificação do arquivo: {mod_time.strftime('%d/%m/%Y %H:%M:%S')}")

        with open(PROTOCOLOS_AGENTE_CSV, encoding="utf-8") as f:
            header = f.readline().strip().split(";")
            found = False
            for line in f:
                cols = line.strip().split(";")
                dados = dict(zip(header, cols))
                if dados.get("Placa") == "FMO9H32":
                    found = True
                    campos_chave = [
                        "Protocolo (BD)", "Placa", "Informação Adicional 2",
                        "Status do Protocolo", "Próximo Acompanhamento",
                        "Etapa Atual", "SLA Execução", "Prazo Real Execução",
                        "Total de Acompanhamentos",
                        "Status Próximo Acompanhamento", "Nome",
                    ]
                    for campo in campos_chave:
                        print(f"      {campo}: {dados.get(campo, 'N/A')}")

                    # Extrair datas de acompanhamento do campo
                    acomps_text = dados.get("Acompanhamentos", "")
                    datas_acomp = re.findall(r'\[ Data Cadastro:\s*(\d{2}/\d{2}/\d{2})', acomps_text)
                    print(f"\n      Datas de acompanhamento na saída ({len(datas_acomp)}):")
                    for d in datas_acomp:
                        print(f"        - {d}")
                    break
            if not found:
                print("      [OK] FMO9H32 NÃO está no CSV de saída (foi removido da fila)")
    else:
        print(f"      [ERRO] Arquivo não encontrado!")

    # 6c. Comparação e diagnóstico
    print("\n  6c. DIAGNÓSTICO:")
    print("      ─────────────────────────────────────────────────────────")
    print("      O dashboard (Power BI) lê os dados de:")
    print("        - protocolos_agentes → protocolos_agente.csv (via SharePoint)")
    print("        - protocolos_geral   → relatorioAcompanhamento.csv (fonte)")
    print()
    print("      CADEIA DE ATUALIZAÇÃO:")
    print("        1. relatorioAcompanhamento.csv é atualizado (origem externa)")
    print("        2. O notebook Python lê esse CSV e gera protocolos_agente.csv")
    print("        3. O Power BI Service faz refresh e lê ambos CSVs via SharePoint")
    print()
    print("      POSSÍVEIS CAUSAS DE DESSINCRONIA:")
    print("        a) O notebook rodou ANTES do relatorioAcompanhamento ser atualizado")
    print("           → O CSV de saída foi gerado com dados antigos")
    print("        b) O Power BI fez refresh ANTES do notebook rodar")
    print("           → O dashboard mostra o CSV de saída desatualizado")
    print("        c) O OneDrive não sincronizou o CSV a tempo")
    print("           → O Power BI Service leu uma versão em cache")
    print()


# ============================================================
# 7. FLUXO DE DADOS COMPLETO
# ============================================================
def explorar_fluxo():
    separador("7. FLUXO DE DADOS E CRONOLOGIA IDEAL")

    print("  FLUXO COMPLETO:")
    print()
    print("  ┌──────────────────────────────────────────────────────────┐")
    print("  │  ETAPA 1: Fonte Externa (Automática)                    │")
    print("  │  HH:00  relatorioAcompanhamento.csv atualizado          │")
    print("  │         (sincronizado via SharePoint → OneDrive)        │")
    print("  │         ~8 min para sincronizar na nuvem                │")
    print("  ├──────────────────────────────────────────────────────────┤")
    print("  │  ETAPA 2: Notebook Python (Task Scheduler)              │")
    print("  │  HH:10  atualizador.py executa gestor_filas_*.ipynb     │")
    print("  │         Lê: relatorioAcompanhamento.csv (fonte)         │")
    print("  │         Gera: protocolos_agente.csv (fila filtrada)     │")
    print("  │         ~2 min para executar                            │")
    print("  ├──────────────────────────────────────────────────────────┤")
    print("  │  ETAPA 3: Sincronização OneDrive                        │")
    print("  │  HH:12  protocolos_agente.csv sobe para SharePoint      │")
    print("  │         ~3 min para sincronizar                         │")
    print("  ├──────────────────────────────────────────────────────────┤")
    print("  │  ETAPA 4: Refresh Power BI Service                      │")
    print("  │  HH:20  Modelo semântico faz refresh agendado           │")
    print("  │         Lê protocolos_agente.csv e relatorioAcomp*.csv  │")
    print("  │         via Web.Contents (SharePoint URL)               │")
    print("  │         Dashboard atualizado para os usuários           │")
    print("  └──────────────────────────────────────────────────────────┘")
    print()
    print("  ⚠️  PROBLEMA ATUAL:")
    print("  Se qualquer etapa sai da ordem, o dashboard mostra dados velhos.")
    print()
    print("  FONTES DE DADOS DO MODELO SEMÂNTICO:")

    # Extrair URLs do modelo
    for tmdl_file in sorted(TABLES_DIR.glob("*.tmdl")):
        if "LocalDateTable" in tmdl_file.name or "DateTableTemplate" in tmdl_file.name:
            continue
        conteudo = tmdl_file.read_text(encoding="utf-8")
        urls = re.findall(r'Web\.Contents\("([^"]+)"\)', conteudo)
        table_match = re.match(r"table\s+'?([^'\n]+)'?", conteudo)
        table_name = table_match.group(1).strip() if table_match else tmdl_file.stem
        
        if urls:
            for url in urls:
                print(f"    {table_name} → {url}")


# ============================================================
# 8. VERIFICAÇÃO DE TIMESTAMPS
# ============================================================
def verificar_timestamps():
    separador("8. VERIFICAÇÃO DE TIMESTAMPS DOS ARQUIVOS")

    arquivos = {
        "relatorioAcompanhamento.csv (fonte)": RELATORIO_ACOMPANHAMENTO,
        "protocolos_agente.csv (saída notebook)": PROTOCOLOS_AGENTE_CSV,
    }

    for desc, path in arquivos.items():
        if path.exists():
            mod = datetime.fromtimestamp(path.stat().st_mtime)
            size_mb = path.stat().st_size / (1024 * 1024)
            print(f"  {desc}")
            print(f"    Última modificação: {mod.strftime('%d/%m/%Y %H:%M:%S')}")
            print(f"    Tamanho: {size_mb:.2f} MB")
            print()
        else:
            print(f"  {desc}")
            print(f"    [NÃO ENCONTRADO] {path}")
            print()

    # Comparar
    if RELATORIO_ACOMPANHAMENTO.exists() and PROTOCOLOS_AGENTE_CSV.exists():
        t_fonte = RELATORIO_ACOMPANHAMENTO.stat().st_mtime
        t_saida = PROTOCOLOS_AGENTE_CSV.stat().st_mtime
        diff_min = (t_fonte - t_saida) / 60

        if diff_min > 0:
            print(f"  ⚠️  A FONTE é {abs(diff_min):.0f} min MAIS NOVA que a saída!")
            print(f"     → O notebook precisa rodar novamente para atualizar o CSV.")
        else:
            print(f"  ✅ A saída é {abs(diff_min):.0f} min mais nova que a fonte.")


# ============================================================
# 9. ANÁLISE DA LÓGICA PYTHON
# ============================================================
def analisar_logica_python():
    separador("9. ANÁLISE DA LÓGICA PYTHON (main_lm.py)")

    main_file = BASE_DIR / "main_lm.py"
    if not main_file.exists():
        print("  [ERRO] main_lm.py não encontrado!")
        return

    conteudo = main_file.read_text(encoding="utf-8")

    # Filtros aplicados ao DataFrame
    print("  FILTROS APLICADOS AOS DADOS:")
    filtros = re.findall(r"(df\s*=\s*df\[.+?\])", conteudo, re.DOTALL)
    for i, f in enumerate(filtros, 1):
        f_clean = f.strip().replace("\n", " ").replace("  ", " ")
        if len(f_clean) > 200:
            f_clean = f_clean[:200] + "..."
        print(f"  {i}. {f_clean}")
        print()

    # Filtro crítico: Próximo Acompanhamento
    print("\n  FILTRO CRÍTICO — Próximo Acompanhamento:")
    if "hora_atual" in conteudo and "acomp_futuro" in conteudo:
        print("  ✅ Filtro usa 'hora_atual' (corrigido)")
        print("     → Remove da fila protocolos com Próximo Acomp > hora_atual")
    elif "amanha" in conteudo:
        print("  ⚠️  Filtro usa 'amanha' (BUG!)")
        print("     → Só remove protocolos com Próximo Acomp >= início do dia seguinte")
        print("     → Protocolos com retorno HOJE ficam na fila indevidamente!")
    else:
        print("  ❓ Filtro não identificado — verificar manualmente.")

    # Verificar onde o CSV é salvo
    exports = re.findall(r"\.to_csv\('([^']+)'", conteudo)
    print("\n  ARQUIVOS EXPORTADOS:")
    for e in exports:
        print(f"    → {e}")


# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    print("╔" + "═"*78 + "╗")
    print("║  EXPLORAÇÃO DO PROJETO: Gestor de Filas Acompanhamento - LM" + " "*17 + "║")
    print("║  Data da análise: " + datetime.now().strftime('%d/%m/%Y %H:%M:%S') + " "*38 + "║")
    print("╚" + "═"*78 + "╝")

    explorar_arquitetura()
    explorar_relacionamentos()
    explorar_tabelas()
    explorar_medidas()
    explorar_roles()
    diagnosticar_fmo9h32()
    explorar_fluxo()
    verificar_timestamps()
    analisar_logica_python()

    separador("CONCLUSÃO")
    print("""  RESUMO DO DIAGNÓSTICO:
  
  A cadeia de atualização tem 4 etapas sequenciais:
    1. Fonte (relatorioAcompanhamento.csv) atualiza a cada hora
    2. Notebook Python roda 10 min depois e gera protocolos_agente.csv
    3. OneDrive sincroniza o CSV para o SharePoint
    4. Power BI Service faz refresh do modelo semântico
  
  CAUSAS IDENTIFICADAS para protocolos "presos" na fila:
  
  ✦ BUG CORRIGIDO: O filtro de "Próximo Acompanhamento" comparava com
    "amanhã 00:00" em vez do horário atual. Protocolos acompanhados hoje
    com retorno ainda hoje permaneciam na fila.
  
  ✦ TIMING: O notebook pode rodar ANTES de o relatorioAcompanhamento.csv
    estar atualizado. Solução: horários ajustados para HH:10.
  
  ✦ REFRESH PBI: O modelo semântico no Power BI Service precisa fazer
    refresh DEPOIS do notebook gerar o CSV atualizado.
    Recomendação: agendar refresh no Power BI Service para HH:20.
  
  ✦ WAKE: O PC pode estar em standby quando a tarefa dispara.
    Solução: WakeToRun habilitado no Task Scheduler.
  
  AÇÕES PENDENTES:
    1. Re-executar setup_task_scheduler.bat (aplicar horários HH:10 + WakeToRun)
    2. Agendar refresh do modelo semântico no PBI Service para HH:20
       (08:20, 09:20, 10:20... 18:20)
    3. Monitorar se a cadeia funciona corretamente por 1-2 dias
""")
