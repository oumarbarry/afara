#!/usr/bin/env bash
# Same sentence through the three engines. Starts llama-server for InkubaLM if nothing listens on :8080.
# Usage: ./demo.sh   (needs `afara` installed and llama.cpp on PATH)
set -euo pipefail
cd "$(dirname "$0")"
GGUF=${AFARA_GGUF:-../../models/InkubaLM-0.4B.Q8_0.gguf}  # path to an InkubaLM GGUF
started=""
if ! curl -sf http://127.0.0.1:8080/health >/dev/null 2>&1 && [ -f "$GGUF" ]; then
  llama-server -m "$GGUF" --port 8080 >/dev/null 2>&1 &
  started=$!
  trap 'kill $started' EXIT
  until curl -sf http://127.0.0.1:8080/health >/dev/null 2>&1; do sleep 0.5; done
fi

while IFS= read -r line; do
  echo "== $line"
  afara compare "$line" --from swh_Latn --to eng_Latn
  echo
done <<'EOF'
Andika kazi ya Python inayohesabu wastani wa orodha ya namba.
Kwa nini msimbo wangu unashindwa wakati orodha ni tupu?
EOF
