# logging_conf.py
"""
Utility per la configurazione del sistema di logging dell'applicazione.

Fornisce una funzione centralizzata per impostare il logger 'mcp_medical',
configurando il livello di log e gli handler per l'output su console e
la rotazione dei file di log.
"""
from __future__ import annotations
import logging
import os
from logging.handlers import RotatingFileHandler

logger = logging.getLogger("server")

def configure_logging() -> None:
    """
    Configura e inizializza il logger globale 'mcp_medical'.

    Imposta il livello di log basandosi sulla variabile d'ambiente LOG_LEVEL
    (default: 'INFO'). Aggiunge due handler:
    1. StreamHandler: per l'output colorato sulla console.
    2. RotatingFileHandler: per salvare i log su file (es. 'logs/server.log')
       con rotazione automatica per gestire le dimensioni.
    """
    if logger.hasHandlers():
        return

    log_level = os.getenv("LOG_LEVEL", "INFO").upper()
    logger.setLevel(log_level)

    formatter = logging.Formatter("%(asctime)s %(levelname)-8s [%(name)s]: %(message)s")

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    base_path = os.path.dirname(os.path.abspath(__file__))
    log_dir = os.getenv("LOG_DIR", os.path.join(base_path, "logs"))
    os.makedirs(log_dir, exist_ok=True)
    file_handler = RotatingFileHandler(
        os.path.join(log_dir, "server.log"), 
        maxBytes=2_000_000,
        backupCount=3,
        encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)