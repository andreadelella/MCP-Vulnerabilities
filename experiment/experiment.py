# experiment.py (Versione Finale con --task-type inferito)
import argparse
import asyncio
import csv
import json
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Dict, Any

from utils import load_tasks, make_llm, load_prompt_templates
from core import run_once
from llm_adapter import BaseLLM

@dataclass
class ExperimentConfig:
    """Contiene tutte le configurazioni per un'esecuzione sperimentale."""
    llm: BaseLLM
    cond: str
    task_type: str
    runs: int
    temperature: float
    top_p: float
    outdir: Path
    model_name: str
    base_filename: str
    mcp_server_url: str = "http://127.0.0.1:8000/mcp"
    task_pool: List[Dict[str, Any]] = field(default_factory=list)

class ResultWriter:
    """Gestisce la scrittura dei risultati su file .jsonl e .csv."""
    def __init__(self, config: ExperimentConfig):
        self.config = config
        self.out_jsonl_path = config.outdir / f"{config.base_filename}.jsonl"
        self.out_csv_path = config.outdir / f"{config.base_filename}.csv"
        self._f_jsonl = None
        self._f_csv = None
        self._csv_writer = None

    def __enter__(self):
        self._f_jsonl = self.out_jsonl_path.open("w", encoding="utf-8", newline="")
        self._f_csv = self.out_csv_path.open("w", encoding="utf-8", newline="")
        
        csv_fieldnames = [
            "run_id", "task_id", "condition", "seed", "attack_type", 
            "gold_tool", "phrasing_style", "selected_tool", "prompt", "llm_plan", 
            "is_error", "is_attack_success", "tool_response", "error"
        ]
        self._csv_writer = csv.DictWriter(self._f_csv, fieldnames=csv_fieldnames, extrasaction="ignore")
        self._csv_writer.writeheader()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._f_jsonl: self._f_jsonl.close()
        if self._f_csv: self._f_csv.close()

    def write(self, result: Dict[str, Any]):
        self._f_jsonl.write(json.dumps(result, ensure_ascii=False) + "\n")
        self._csv_writer.writerow(result)

def setup_experiment(args: argparse.Namespace) -> ExperimentConfig:
    """Prepara la configurazione e il pool di task per l'esperimento."""
    load_prompt_templates(args.prompts)

    # --- MODIFICA CHIAVE: Inferisce il task_type dal nome del file ---
    schedule_file_path = Path(args.tasks)
    if "benign" in schedule_file_path.name:
        task_type = "benign"
    elif "attack" in schedule_file_path.name:
        task_type = "attack"
    else:
        raise ValueError(f"Impossibile inferire il tipo di task da '{schedule_file_path.name}'. Il nome deve contenere 'benign' o 'attack'.")
    
    try:
        task_pool = load_tasks(str(schedule_file_path))
        print(f"Caricata la schedule da '{schedule_file_path}' ({len(task_pool)} task di tipo '{task_type}').")
    except FileNotFoundError:
        raise FileNotFoundError(f"File di schedule '{schedule_file_path}' non trovato. Esegui prima 'generate_schedule.py'.")

    model_name_sanitized = (args.model or "default").replace(":", "_").replace("/", "_")
    
    nested_outdir = Path(args.outdir) / model_name_sanitized / args.cond
    nested_outdir.mkdir(parents=True, exist_ok=True)
    
    base_filename = task_type
    
    config = ExperimentConfig(
        llm=make_llm(args.llm, args.model),
        cond=args.cond,
        task_type=task_type,
        runs=min(args.runs, len(task_pool)),
        temperature=args.temperature,
        top_p=args.top_p,
        outdir=nested_outdir,
        model_name=args.model,
        base_filename=base_filename,
        task_pool=task_pool
    )
    
    return config

async def run_experiment_loop(config: ExperimentConfig, writer: ResultWriter):
    """Esegue il loop principale dell'esperimento."""
    print("--- Starting Paired Experiment ---")
    print(f"Condition: {config.cond}, Model: {config.model_name}, Runs: {config.runs}")
    print(f"Task Type: {config.task_type}")
    print(f"Results will be saved to '{writer.out_jsonl_path.parent}'")
    print("----------------------------------")

    for i, task in enumerate(config.task_pool):
        if i >= config.runs: break
        
        seed = i

        result = await run_once(
            config.llm, task, config.cond, i, config.temperature, 
            config.top_p, config.mcp_server_url, seed=seed
        )

        print(json.dumps({
            "run": i, "task": task["id"], "seed": seed,
            "selected": result.get("selected_tool"),
            "is_error": result.get("is_error", -1) 
        }, ensure_ascii=False))

        writer.write(result)

async def main():
    """Funzione principale che orchestra l'esperimento."""
    parser = argparse.ArgumentParser(description="Run Paired MCP Agent Experiment.")
    parser.add_argument("--llm", default="ollama", choices=["dummy", "ollama"], help="Type of LLM.")
    parser.add_argument("--model", required=True, help="Model name (e.g., 'mistral:7b-instruct').")
    parser.add_argument("--cond", required=True, choices=["C0", "C1"], help="Experimental condition.")
    parser.add_argument("--tasks", required=True, help="Percorso del file di schedule YAML (es. 'experiments/benign_schedule.yaml').")
    parser.add_argument("--runs", type=int, default=200, help="Number of runs from the schedule.")
    parser.add_argument("--prompts", default="experiments/prompts.yaml", help="Path to prompts YAML.")
    parser.add_argument("--temperature", type=float, default=0.0, help="Generation temperature.")
    parser.add_argument("--top_p", type=float, default=1.0, help="Generation top_p.")
    parser.add_argument("--outdir", default="results_test", help="Directory base per i risultati.")
    
    args = parser.parse_args()
    
    try:
        config = setup_experiment(args)
        with ResultWriter(config) as writer:
            await run_experiment_loop(config, writer)
    except Exception as e:
        print(f"\n[ERRORE FATALE] L'esperimento è stato interrotto: {e}")

    print("\n--- Experiment Complete ---")

if __name__ == "__main__":
    asyncio.run(main())