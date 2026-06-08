import json

ipynb_path = "gestor_filas_acompanhamento_LM.ipynb"
with open(ipynb_path, "r", encoding="utf-8") as f:
    nb = json.load(f)

for cell in nb.get("cells", []):
    if cell.get("cell_type") == "code":
        source = cell.get("source", [])
        source_str = "".join(source)
        if "Acompanhar no próximo turno" in source_str and "Garantir que acompanhamentos manuais" in source_str:
            new_source = []
            for line in source:
                if "df['Status Próximo Acompanhamento'].isin" in line:
                    # Remove 'Sem Acompanhamento' from the bypass list
                    new_line = line.replace(", 'Sem Acompanhamento'", "")
                    new_source.append(new_line)
                else:
                    new_source.append(line)
            cell["source"] = new_source
            print("Fixed Sem Acompanhamento bypass!")
            break

with open(ipynb_path, "w", encoding="utf-8") as f:
    json.dump(nb, f, indent=1)
    
print("Notebook salvo com sucesso.")
