#!/usr/bin/env bash
# Pull the shortlisted models, smallest first, and report what failed.
#
# Smallest first on purpose: if a name is wrong or a tag has moved, it is
# discovered in seconds rather than after a 9 GB download.
OLLAMA="/c/Users/sahil/AppData/Local/Programs/Ollama/ollama.exe"

MODELS=(
  "qwen3:1.7b"
  "granite4:3b"
  "qwen3:4b"
  "mistral:7b"
  "hermes3:8b"
  "llama3-groq-tool-use:8b"
  "qwen3:8b"
  "qwen3:14b"
)

ok=(); fail=()
for m in "${MODELS[@]}"; do
  echo "=============================================================="
  echo ">>> PULL $m   ($(date +%H:%M:%S))"
  echo "=============================================================="
  if "$OLLAMA" pull "$m" 2>&1 | tail -3; then
    ok+=("$m");   echo ">>> OK   $m"
  else
    fail+=("$m"); echo ">>> FAIL $m"
  fi
done

echo
echo "=============================================================="
echo "PULL SUMMARY"
echo "=============================================================="
printf '  OK   %s\n' "${ok[@]}"
[ ${#fail[@]} -gt 0 ] && printf '  FAIL %s\n' "${fail[@]}"
echo "done $(date +%H:%M:%S)"
