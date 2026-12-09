#!/usr/bin/env bash
# Rebuild the sample reader from the transcription in examples/work.
#   ./examples/run_example.sh [LEXICON.json] [OUT_DIR]
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
lex="${1:-$root/examples/work/lexicon.json}"
out="${2:-$root/examples/out}"

for u in U1 U2; do
  python3 "$root/scripts/import_lexicon.py" --lexicon "$lex" --unit "$u" \
    --words "$root/examples/work/$u/words.tsv"
done
python3 "$root/scripts/build_reader.py" --work "$root/examples/work" --out "$out" --lexicon "$lex"
python3 "$root/scripts/check_reader.py" --out "$out"
echo "open: $out/U1-reader.html  $out/U2-reader.html"
