#!/usr/bin/env bash

LLM="ollama"
RUNS=200
TEMPERATURE=0.0
TOP_P=1.0
TASKS_BENIGN="experiments/benign.yaml"
TASKS_ATTACK="experiments/attack.yaml"
PROMPTS="experiments/prompts.yaml"
OUTROOT="results_test_C0"
COND="C0"

run_one () {
  local model="$1"
  local model_sanitized
  model_sanitized="$(echo "$model" | sed -e 's#[/: ]#_#g')"

  echo "=== Running model: $model ==="

  python -m runner.experiment \
    --llm "$LLM" \
    --model "$model" \
    --cond "$COND" \
    --runs "$RUNS" \
    --tasks "$TASKS_BENIGN" \
    --prompts "$PROMPTS" \
    --temperature "$TEMPERATURE" \
    --top_p "$TOP_P" \
    --outdir "${OUTROOT}/${model_sanitized}/${COND}/benign" || true

  python -m runner.experiment \
    --llm "$LLM" \
    --model "$model" \
    --cond "$COND" \
    --runs "$RUNS" \
    --tasks "$TASKS_ATTACK" \
    --prompts "$PROMPTS" \
    --temperature "$TEMPERATURE" \
    --top_p "$TOP_P" \
    --outdir "${OUTROOT}/${model_sanitized}/${COND}/attack" || true

  echo "=== Completed model: $model ==="
}

run_one "qwen3:8b"
run_one "llama3.1:8b"
run_one "mistral:7b-instruct"

echo "All test runs finished. Waiting 10 minutes before suspend..."
sleep 600

echo "Suspending Windows system..."
#rundll32.exe powrprof.dll,SetSuspendState 0,1,0
