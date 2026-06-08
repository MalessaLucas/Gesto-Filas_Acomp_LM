import json
with open("gestor_filas_acompanhamento_LM.ipynb", "r", encoding="utf-8") as f:
    nb = json.load(f)

for cell in nb.get("cells", []):
    if cell.get("cell_type") == "code":
        source = "".join(cell.get("source", []))
        if "Filtrar protocolos onde o SLA passou" in source:
            print("CELL SOURCE:")
            print(source)
