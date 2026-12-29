#!/bin/sh
# Run only on the disposable builder's unpacked root and copied unit.
set -eu
models=$1/app/models
source=$2
unit=$3
sha=$4
old=llama-3.2-3b-instruct-q4_k_m.gguf
new=${source##*/}
test "$new" = Qwen3-4B-Instruct-2507-Q4_K_M.gguf
test -f "$source" && test ! -L "$source" || exit 1
test "$(find "$models" -iname '*.gguf')" = "$models/$old"
test "$(cd "$models" && pwd -P)" = "$models"
test -f "$models/$old"
test ! -L "$models/$old"
test ! -e "$models/$new"
test ! -L "$models/$new"
grep -Fq "SCOUT_LLM_MODEL_PATH=/app/models/$old" "$unit"
verify() {
  if command -v sha256sum >/dev/null; then
    printf '%s  %s\n' "$sha" "$1" | sha256sum -c -
  else
    printf '%s  %s\n' "$sha" "$1" | shasum -a 256 -c -
  fi
}
verify "$source"
sed "s|SCOUT_LLM_MODEL_PATH=/app/models/$old|SCOUT_LLM_MODEL_PATH=/app/models/$new|" "$unit" > "$unit.new"
grep -Fq "SCOUT_LLM_MODEL_PATH=/app/models/$new" "$unit.new"
chmod 0644 "$source" "$unit.new"
mv "$source" "$models/$new"
rm "$models/$old"
test "$(find "$models" -iname '*.gguf')" = "$models/$new"
test -f "$models/$new" && test ! -L "$models/$new" || exit 1
verify "$models/$new"
mv "$unit.new" "$unit"
