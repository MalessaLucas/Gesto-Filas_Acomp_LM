import json

ipynb_path = "gestor_filas_acompanhamento_LM.ipynb"
with open(ipynb_path, "r", encoding="utf-8") as f:
    nb = json.load(f)

for cell in nb.get("cells", []):
    if cell.get("cell_type") == "code":
        source = cell.get("source", [])
        source_str = "".join(source)
        if "# Filtro pela etapa ou Fila Recall" in source_str or "df['Fila'] == 'RECALL'" in source_str:
            new_source = []
            for line in source:
                new_source.append(line)
                if "(df['Informação Adicional 2'] == 'BRF')" in line:
                    new_source[-1] = new_source[-1].replace('\n', ' |\n')
                    new_source.append("\n    # Garantir que acompanhamentos manuais importantes aparecam independentemente do SLA\n")
                    new_source.append("    (df['Status Próximo Acompanhamento'].isin(['Acompanhar no turno', 'Acompanhar no próximo turno', 'Sem Acompanhamento']))\n")
            
            # Simple fallback if the specific BRF line isn't exactly as searched
            if not any("Garantir que acompanhamentos manuais" in x for x in new_source):
                print("BRF line not found exactly, re-writing the whole big filter explicitly.")
                new_source_str = """# Filtrar protocolos onde o SLA passou o prazo da etapa ou a Fila é RECALL
df = df[
    # Gatilho na etapa No Show
    ((df['Etapa Atual'] == 'No Show') & (df['SLA No Show'] >= df['Prazo No Show'])) |

    # Gatilho na etapa Diagnóstico
    ((df['Etapa Atual'] == 'Diagnóstico') & (df['SLA Diagnóstico'] >= df['Prazo Diagnóstico'])) |

    # Gatilho na etapa Execução
    ((df['Etapa Atual'] == 'Execução do serviço') & (df['SLA Execução'] >= df['Prazo Real Execução'])) |

    # Fila RECALL
    (df['Fila'] == 'RECALL') |

    # Filtro de BRF, Preventiva e Imobilizado há 4 horas ou mais
    ((df['Informação Adicional 2'] == 'BRF') & (df['tipo_solicitacao'] == 'Preventiva') & ((df['SLA Diagnóstico'] + df['SLA Execução']) > 4)) |

    # Garantir que acompanhamentos manuais importantes apareçam independentemente do SLA
    (df['Status Próximo Acompanhamento'].isin(['Acompanhar no turno', 'Acompanhar no próximo turno', 'Sem Acompanhamento']))
]"""
                cell["source"] = [line + "\n" if i < len(new_source_str.split('\n')) - 1 else line for i, line in enumerate(new_source_str.split('\n'))]
            else:
                cell["source"] = new_source
            print("Modified big filter cell!")
            break

with open(ipynb_path, "w", encoding="utf-8") as f:
    json.dump(nb, f, indent=1)
    
print("Notebook salvo com sucesso.")
