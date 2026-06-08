import json

ipynb_path = "gestor_filas_acompanhamento_LM.ipynb"
with open(ipynb_path, "r", encoding="utf-8") as f:
    nb = json.load(f)

for cell in nb.get("cells", []):
    if cell.get("cell_type") == "code":
        source = "".join(cell.get("source", []))
        if "acomp_futuro = df[df['Próximo Acompanhamento']" in source:
            source = source.replace(
                "df = df[~df['Protocolo (BD)'].isin(acomp_futuro['Protocolo (BD)'])]",
                "df = df[~df['Protocolo (BD)'].isin(acomp_futuro['Protocolo (BD)'])]\n\n# Filtrando os casos onde a Data Agendada está no futuro E não possuem retorno manual (Sem Acompanhamento)\nagendamento_futuro = df[\n    (pd.to_datetime(df['Data Agendada'], errors='coerce').dt.date > hora_atual.date()) &\n    (df['Status Próximo Acompanhamento'] == 'Sem Acompanhamento')\n]\ndf = df[~df['Protocolo (BD)'].isin(agendamento_futuro['Protocolo (BD)'])]\n"
            )
            
            # Put back into lines
            cell["source"] = [line + "\n" if i < len(source.split('\n')) - 1 else line for i, line in enumerate(source.split('\n'))]
            print("Fixed Data Agendada no Futuro filter!")
            break

with open(ipynb_path, "w", encoding="utf-8") as f:
    json.dump(nb, f, indent=1)
    
print("Notebook salvo com sucesso.")
