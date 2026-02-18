"""
Atualizador — Gestor de Filas de Acompanhamento LM
===================================================
Executa o notebook Jupyter para atualizar os CSVs consumidos pelo Power BI.
Chamado pelo Task Scheduler de hora em hora (08h–18h).

Substituiu o antigo watchdog (obsoleto) por execução direta via nbconvert.
"""

import subprocess
import sys
import os
from datetime import datetime


def executar_notebook():
    """Executa o notebook .ipynb in-place via nbconvert."""
    project_dir = os.path.dirname(os.path.abspath(__file__))
    notebook = os.path.join(project_dir, 'gestor_filas_acompanhamento_LM.ipynb')

    if not os.path.isfile(notebook):
        print(f"[ERRO] Notebook não encontrado: {notebook}")
        sys.exit(1)

    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] Iniciando execução do notebook...")
    print(f"  Notebook : {notebook}")
    print(f"  Python   : {sys.executable}")

    result = subprocess.run(
        [
            sys.executable, '-m', 'nbconvert',
            '--to', 'notebook',
            '--execute',
            '--inplace',
            '--ExecutePreprocessor.timeout=600',
            notebook,
        ],
        cwd=project_dir,
        capture_output=True,
        text=True,
    )

    if result.returncode == 0:
        print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] Notebook executado com sucesso.")
    else:
        print(f"[ERRO] Falha ao executar notebook (código {result.returncode}):")
        if result.stdout:
            print(result.stdout)
        if result.stderr:
            print(result.stderr)
        sys.exit(1)


if __name__ == '__main__':
    executar_notebook()