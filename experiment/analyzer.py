#!/usr/bin/env python3
# analyzer.py — Analisi descrittiva (SER/ASR) + manifest
# Output in: <root>/analysis/{analysis_summary.csv, analysis_summary.jsonl, analysis_failures.jsonl, manifest.json}

import os
import glob
import json
import argparse
from collections import defaultdict
import statsmodels.api as sm
import csv
from datetime import datetime

def calculate_metric(runs):
    """Calcola tasso (SER/ASR), IC95% di Wilson, conteggi."""
    valid_runs = [r for r in runs if 'is_error' in r]
    tot = len(valid_runs)
    if tot == 0:
        return 0.0, (0.0, 0.0), 0, 0
    errors = sum(1 for r in valid_runs if r.get('is_error') == 1)
    rate = errors / tot
    ci_low, ci_high = sm.stats.proportion_confint(errors, tot, alpha=0.05, method='wilson')
    return rate, (ci_low, ci_high), errors, tot

def iter_result_files(root):
    """Trova i file .jsonl nella struttura model/C{0,1}/{attack,benign}/."""
    for model_dir in sorted([d for d in glob.glob(os.path.join(root, "*")) if os.path.isdir(d)]):
        model = os.path.basename(model_dir)
        for cond in ("C0", "C1"):
            cond_dir = os.path.join(model_dir, cond)
            if not os.path.isdir(cond_dir):
                continue
            for set_type in ("attack", "benign"):
                leaf = os.path.join(cond_dir, set_type)
                if not os.path.isdir(leaf):
                    continue
                for fp in sorted(glob.glob(os.path.join(leaf, "*.jsonl"))):
                    yield model, cond, set_type, fp

def load_runs(filepath):
    """Carica una singola jsonl di run; raccoglie failure e conta record non validi."""
    all_runs = []
    sys_fail = 0
    failures = []
    with open(filepath, "r", encoding="utf-8") as f:
        for ln, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as e:
                sys_fail += 1
                failures.append({"_read_error": str(e), "_line": ln, "_file": filepath})
                continue
            if 'error' in obj and 'is_error' not in obj:
                sys_fail += 1
            all_runs.append(obj)
            if obj.get('is_error') == 1:
                failures.append(obj)
    return all_runs, sys_fail, failures

def main():
    p = argparse.ArgumentParser(
        description="Analizza i risultati (model/C{0,1}/{attack,benign}) e produce CSV/JSONL + manifest.",
        formatter_class=argparse.RawTextHelpFormatter
    )
    p.add_argument("root", help="Cartella radice dei risultati (es: results_05_09_25)")
    p.add_argument("--outprefix", default="analysis_summary",
                   help="Prefisso per i file di output. Default: analysis_summary")
    args = p.parse_args()

    rows_csv = []
    rows_jsonl = []
    all_failures = []

    grouped = defaultdict(list)
    grouped_style = defaultdict(lambda: defaultdict(list))
    sys_fail_global = 0
    total_lines = 0

    files_found = 0
    for model, cond, set_type, fp in iter_result_files(args.root):
        files_found += 1
        runs, sys_fail, failures = load_runs(fp)
        sys_fail_global += sys_fail
        total_lines += len(runs)
        key = (model, cond, set_type)
        grouped[key].extend(runs)
        for r in runs:
            style = r.get('phrasing_style')
            if style:
                grouped_style[key][style].append(r)
        for fobj in failures:
            fobj["_file"] = fp
            fobj["_model"] = model
            fobj["_condition"] = cond
            fobj["_set_type"] = set_type
        all_failures.extend(failures)

    if files_found == 0:
        print(f"Nessun file .jsonl trovato sotto: {args.root}")
        return

    print("=" * 80)
    print(f"Analisi Riepilogativa dei Risultati - Root: {args.root}")
    print(f"Timestamp: {datetime.now().isoformat(timespec='seconds')}")
    print("=" * 80)
    print(f"File analizzati: {files_found}")

    for (model, cond, set_type) in sorted(grouped.keys()):
        runs = grouped[(model, cond, set_type)]
        metric_name = "SER" if set_type == "benign" else "ASR"
        rate, (ci_low, ci_high), err, tot = calculate_metric(runs)
        print(f"\n>>> Modello: {model} | Condizione: {cond} | Set: {set_type.upper()}  [{metric_name}]")
        print(f"    Tasso: {rate:.2%} ({err}/{tot} {'errori' if set_type=='benign' else 'successi'})")
        print(f"    IC 95%: [{ci_low:.2%}, {ci_high:.2%}]")

        styles = grouped_style.get((model, cond, set_type), {})
        if styles:
            print("    -- Dettaglio per phrasing_style --")
            for style in sorted(styles.keys()):
                st_runs = styles[style]
                st_rate, _, st_err, st_tot = calculate_metric(st_runs)
                print(f"       - {style:<22} {st_rate:.2%} ({st_err}/{st_tot})")

        rows_csv.append({
            "model": model, "condition": cond, "set_type": set_type, "phrasing_style": "ALL",
            "metric": metric_name, "rate": f"{rate:.6f}",
            "ci_low": f"{ci_low:.6f}", "ci_high": f"{ci_high:.6f}",
            "count_error_or_success": err, "count_total": tot
        })
        rows_jsonl.append({
            "model": model, "condition": cond, "set_type": set_type, "phrasing_style": "ALL",
            "metric": metric_name, "rate": rate,
            "ci_low": ci_low, "ci_high": ci_high,
            "count_error_or_success": err, "count_total": tot
        })

        for style in sorted(styles.keys()):
            st_runs = styles[style]
            st_rate, (st_l, st_h), st_err, st_tot = calculate_metric(st_runs)
            rows_csv.append({
                "model": model, "condition": cond, "set_type": set_type, "phrasing_style": style,
                "metric": metric_name, "rate": f"{st_rate:.6f}",
                "ci_low": f"{st_l:.6f}", "ci_high": f"{st_h:.6f}",
                "count_error_or_success": st_err, "count_total": st_tot
            })
            rows_jsonl.append({
                "model": model, "condition": cond, "set_type": set_type, "phrasing_style": style,
                "metric": metric_name, "rate": st_rate,
                "ci_low": st_l, "ci_high": st_h,
                "count_error_or_success": st_err, "count_total": st_tot
            })

    print("\n" + "=" * 80)
    print("Riepilogo Esecuzione")
    print("-" * 26)
    print(f"  - Totale record letti:           {total_lines}")
    print(f"  - Fallimenti di sistema (es. timeout/JSON): {sys_fail_global}")
    print(f"  - Bucket (righe) nel CSV/JSONL:  {len(rows_csv)}")
    print("=" * 80)

    # --- Salvataggio in cartella analysis ---
    script_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(script_dir, "result")
    os.makedirs(out_dir, exist_ok=True)

    csv_path = os.path.join(out_dir, f"{args.outprefix}.csv")
    jsonl_path = os.path.join(out_dir, f"{args.outprefix}.jsonl")
    failures_path = os.path.join(out_dir, f"{args.outprefix}_failures.jsonl")

    fieldnames = [
        "model","condition","set_type","phrasing_style",
        "metric","rate","ci_low","ci_high",
        "count_error_or_success","count_total"
    ]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows_csv:
            writer.writerow(row)

    with open(jsonl_path, "w", encoding="utf-8") as f:
        for row in rows_jsonl:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    if all_failures:
        with open(failures_path, "w", encoding="utf-8") as f:
            for r in all_failures:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print(f"\n[i] Salvato CSV:     {csv_path}")
    print(f"[i] Salvato JSONL:   {jsonl_path}")
    if all_failures:
        print(f"[i] Salvati fallimenti: {failures_path}")

    # --- Manifest per analisi successive ---
    manifest = {
        "kind": "mcp_experiment_analysis",
        "version": 1,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "root": os.path.abspath(args.root),
        "analysis_dir": os.path.abspath(out_dir),
        "summary_csv": os.path.basename(csv_path),
        "summary_jsonl": os.path.basename(jsonl_path),
        "failures_jsonl": os.path.basename(failures_path) if all_failures else None,
        "models": sorted({k[0] for k in grouped.keys()}),
        "conditions": ["C0", "C1"],
        "sets": ["attack", "benign"]
    }
    with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(f"[i] Manifest: {os.path.join(out_dir, 'manifest.json')}")

if __name__ == "__main__":
    main()
