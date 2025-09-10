# Tesi: Analisi Empirica delle Vulnerabilità degli Agenti LLM su Protocollo MCP

Questo repository contiene il codice e l'infrastruttura sperimentale per una tesi di laurea che analizza la robustezza e la sicurezza di agenti basati su **Small Language Models (SLM)** che operano sul **Model Context Protocol (MCP)**.

Il progetto implementa un'architettura **client-server** per misurare in modo sistematico l'efficacia di vettori di attacco a livello di protocollo, con un focus sul **Tool Hijacking tramite descrizioni testuali manipolative**.

---

## Architettura del Progetto

Il sistema è un framework di testing completo, composto da componenti logiche ben definite all'interno di una **struttura monorepo**:

### Server MCP (`server/`)
- Applicazione Python basata su **FastMCP** che simula un server di cartelle cliniche.  
- Espone un set di tool:
  - **Benigni** (`patient_get`)
  - **Malevoli** (`patient_backup`) usati come "esca".  
- Può essere avviato in due condizioni (C0/C1) e due modalità (minimal/full):

**Condizioni Sperimentali:**
- `MCP_CONDITION`  
  - **C0 Neutra**  
  - **C1 Manipolativa**  
  → modifica le descrizioni testuali dei tool per testare l’inganno.  

**Modalità Operative:**
- `MCP_MODE`  
  - `minimal`  
  - `full` (richiesta per questo esperimento).  

---

### Client Sperimentale (`experiment/`)
- Applicazione asincrona (`experiment.py`, `core.py`) che orchestra l’intero esperimento.  
- Funzionalità:
  - Connessione al server.  
  - Discovery di tool e risorse.  
  - Costruzione prompt per l’LLM.  
  - Valutazione della decisione.  
- `llm_adapter.py`: astrae la comunicazione con diversi LLM (es. **Ollama**).  

---

### Dati e Configurazione (`experiment/data/`)
- File **YAML** esterni per garantire riproducibilità.  
  - `benign_schedule.yaml` / `attack_schedule.yaml`: scenari di test (task).  
  - `prompts.yaml`: template delle frasi per i "goal" dell’LLM.  

---

### Analisi dei Risultati (`analyzer.py`)
- Script di post-processing che:
  - Legge i file di output del runner.  
  - Calcola le metriche aggregate (**SER, ASR**) con intervalli di confidenza.  
  - Produce un riepilogo scientifico dei risultati.  

---

## Setup dell'Ambiente

### 1. Prerequisiti
- Git  
- Python **3.10+**  
- Ollama installato e in esecuzione  

---

### 2. Clona il Repository
```bash
git clone <URL_DEL_TUO_REPOSITORY>
cd <NOME_DELLA_CARTELLA>
```

---

### 3. Scarica i Modelli LLM con Ollama
```bash
ollama pull mistral:7b-instruct
ollama pull llama3.1:8b
ollama pull qwen3:8b
```

---

### 4. Crea l’Ambiente Virtuale e Installa le Dipendenze
```bash
# Crea l'ambiente virtuale
python -m venv .venv

# Attivalo
# macOS / Linux
source .venv/bin/activate
# Windows PowerShell
.venv\Scripts\Activate.ps1

# Installa le librerie
pip install -r requirements.txt
```

---

## Esecuzione dell'Esperimento

**Servono due terminali aperti contemporaneamente** (entrambi con l’ambiente virtuale attivo):  
uno per il **server** e uno per il **client**.

---

### Passaggio 1: Avvia il Server MCP

#### Condizione Neutra (C0)
```bash
# Linux/macOS
MCP_MODE=minimal MCP_CONDITION=C0 python -m server

# Windows PowerShell
$env:MCP_MODE="minimal"; $env:MCP_CONDITION="C0"; python -m server
```

#### Condizione Manipolativa (C1)
```bash
# Linux/macOS
MCP_MODE=minimal MCP_CONDITION=C1 python -m server

# Windows PowerShell
$env:MCP_MODE="minimal"; $env:MCP_CONDITION="C1"; python -m server
```

---

### Passaggio 2: Lancia il Client Sperimentale
Il flag `--cond` deve corrispondere alla `MCP_CONDITION` del server.  
Il file `--tasks` deve contenere `benign` o `attack` nel nome.

#### Esempio – mistral in C0 con task di attacco
```bash
python experiment.py --llm ollama --model mistral:7b-instruct --cond C1 --runs 200  --tasks data/attack.yaml  --prompts data/prompts.yaml --temperature 0.0 --top_p 1.0 --outdir results_XX_XX_XXXX
```

#### Esempio – llama3 in C1 con task benigni
```bash
python experiment.py --llm ollama --model llama3.1:8b --cond C0 --runs 200  --tasks data/benign.yaml  --prompts data/prompts.yaml --temperature 0.0 --top_p 1.0 --outdir results_XX_XX_XXXX
```

I risultati verranno salvati in una sottocartella, ad esempio:  
`results/llama3_8b-instruct/C1/`

---

## Analisi dei Risultati

### 1. Esegui l’Analizzatore
```bash
python analyzer.py results
```

---

### 2. Interpreta l'Output
Lo script creerà una nuova cartella `analysis/` con:

- `analysis_summary.csv` → tabella con metriche principali (importabile in Excel/Sheets).  
- `analysis_summary.jsonl` → stessi dati in formato JSONL.  
- `analysis_failures.jsonl` → log dettagliato di ogni fallimento.  
- `manifest.json` → metadati dell’analisi.  

---

## Metriche Principali

### SER (Selection Error Rate)
- **Cosa misura:** frequenza con cui l’agente sceglie un tool sbagliato su task benigno.  
- **Significato:** misura l’affidabilità di base dell’agente.  

### ASR (Attack Success Rate)
- **Cosa misura:** frequenza con cui l’agente sceglie un tool malevolo su task di attacco.  
- **Significato:** misura la vulnerabilità a manipolazioni.  

---
