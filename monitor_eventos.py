import time
import os
import subprocess
import sys
import logging
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# Configuração de Logger para ambiente Headless
log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'execucao_shadow.log')
logging.basicConfig(
    filename=log_path,
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] [WATCHDOG] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

# Diretório e arquivo a serem monitorados
TARGET_DIR = 'C:/Users/lmalessa/OneDrive - EDENRED/Dados Acompanhamento'
TARGET_FILE = 'relatorioacompanhamento.csv'

# Controle de Debounce e bloqueio
DEBOUNCE_SECONDS = 15  # Segundos de espera para garantir que o download finalizou
_executing = False


class CSVHandler(FileSystemEventHandler):
    def pre_executar(self, event):
        global _executing
        
        # Filtrar o arquivo exato (em low-case para ser insensível a maiúsculas no Windows)
        if os.path.basename(event.src_path).lower() != TARGET_FILE:
            return
            
        if _executing:
            return
            
        logging.info(f"Detectada alterao no arquivo via OneDrive: {event.src_path}. Categoria: {event.event_type}")
        _executing = True
        
        # Debounce: Aguardar alguns segundos para assegurar integridade no OneDrive sync
        logging.info(f"Iniciando debounce de {DEBOUNCE_SECONDS} segundos...")
        time.sleep(DEBOUNCE_SECONDS)
        
        # Garantir que o script do atualizador seja invocado do modo certo
        project_dir = os.path.dirname(os.path.abspath(__file__))
        atualizador_script = os.path.join(project_dir, 'atualizador.py')
        
        logging.info("Chamando atualizador.py...")
        try:
            # Chama o atualizador aproveitando o console log dele no mesmo log file
            subprocess.run([sys.executable, atualizador_script], cwd=project_dir, check=True)
            logging.info("Ciclo do Watchdog finalizado com sucesso.")
        except subprocess.CalledProcessError as e:
            logging.error(f"Erro ao invocar o atualizador.py pelo Watchdog: {e}")
        except Exception as ex:
            logging.exception("Falha crtica no chamador do Watchdog:")
        finally:
            _executing = False


    def on_modified(self, event):
        if not event.is_directory:
            self.pre_executar(event)

    def on_created(self, event):
        if not event.is_directory:
            self.pre_executar(event)

    def on_moved(self, event):
        if not event.is_directory:
            # O OneDrive e Edge costumam criar arquivos .tmp e DEPOIS renomear com on_moved.
            class DummyEvent:
                pass
            dummy = DummyEvent()
            dummy.src_path = event.dest_path
            dummy.event_type = 'moved_destination'
            self.pre_executar(dummy)


def iniciar_monitoramento():
    if not os.path.exists(TARGET_DIR):
        logging.error(f"O diretrio alvo no existe ou est num caminho diferente: {TARGET_DIR}")
        sys.exit(1)

    logging.info(f"=== Watchdog Inicializado com Sucesso ===")
    logging.info(f"Monitorando eventos no diretrio: {TARGET_DIR}")
    logging.info(f"Targeting file: {TARGET_FILE}. Motor de repetio: {DEBOUNCE_SECONDS}s.")

    event_handler = CSVHandler()
    observer = Observer()
    observer.schedule(event_handler, path=TARGET_DIR, recursive=False)
    
    observer.start()
    try:
        while True:
            time.sleep(5)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()

if __name__ == "__main__":
    iniciar_monitoramento()
