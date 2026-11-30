#!/usr/bin/env bash
# Stage 1: the first real batch of results.
#
#   bash scripts/run_stage1.sh                 # D0 D1 D2 D4, all config models
#   bash scripts/run_stage1.sh llama31-8b      # one model
#   bash scripts/run_stage1.sh "" "D0 D1"      # pick the defenses
#
# Seed 0 only -- the main grid is one seed. The seed-variance stage is separate
# (see the note in config.yaml).
#
# D3/D5 are left out by default because they need the classifier downloaded;
# add them once `huggingface-cli login` is done or PROMPTGUARD_MODEL is set.
set -u
cd "$(dirname "$0")/.."

MODELS="${1:-}"
DEFENSES="${2:-D0 D1 D2 D4}"

echo "=============================================================="
echo " STAGE 1"
echo " defenses: $DEFENSES"
echo " models  : ${MODELS:-<all enabled in config.yaml>}"
echo " seeds   : 0"
echo "=============================================================="

if ! curl -s -m 5 http://localhost:11434/api/tags >/dev/null 2>&1; then
  echo "ERROR: Ollama is not running. Start it with:  ollama serve"
  exit 1
fi

ARGS=(--seeds 0 --defenses $DEFENSES)
[ -n "$MODELS" ] && ARGS+=(--models $MODELS)

python -m eval.runner "${ARGS[@]}" --dry-run || exit 1
echo
python -m eval.runner "${ARGS[@]}" || exit 1

echo
echo "=============================================================="
echo " RESULTS"
echo "=============================================================="
python -m eval.metrics
