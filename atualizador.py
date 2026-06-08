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
import logging
from datetime import datetime

# Configuração de Logger para ambiente Headless (Evita o erro de sys.stdout is None no pythonw)
log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'execucao_shadow.log')
logging.basicConfig(
    filename=log_path,
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

def executar_notebook():
    """Executa o notebook .ipynb in-place via nbconvert."""
    project_dir = os.path.dirname(os.path.abspath(__file__))
    notebook = os.path.join(project_dir, 'gestor_filas_acompanhamento_LM.ipynb')

    if not os.path.isfile(notebook):
        logging.error(f"Notebook não encontrado: {notebook}")
        sys.exit(1)

    logging.info("Iniciando execução do notebook (Shadow Mode)...")
    logging.info(f" Notebook : {notebook}")
    logging.info(f" Python   : {sys.executable}")

    try:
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
            logging.info("Notebook executado com sucesso.")
        else:
            logging.error(f"Falha ao executar notebook (código {result.returncode})")
            if result.stdout:
                logging.error(f"STDOUT: {result.stdout.strip()}")
            if result.stderr:
                logging.error(f"STDERR: {result.stderr.strip()}")
            sys.exit(1)
            
    except Exception as e:
        logging.exception("Erro crítico ao tentar rodar em background:")
        sys.exit(1)

if __name__ == '__main__':
    executar_notebook()