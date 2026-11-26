#!/bin/sh
set -eu

repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
plugin_root="$repo_root/plugins/codex"

prompt_command=$(jq -r '.hooks.UserPromptSubmit[0].hooks[0].command' "$plugin_root/hooks/hooks.json")
stop_command=$(jq -r '.hooks.Stop[0].hooks[0].command' "$plugin_root/hooks/hooks.json")

prompt_output=$(printf '{}' | PLUGIN_ROOT="$plugin_root" sh -c "$prompt_command")
stop_output=$(printf '{}' | PLUGIN_ROOT="$plugin_root" sh -c "$stop_command")

printf '%s' "$prompt_output" | jq -e '
  .continue == true and
  (.systemMessage | test("^↑ [0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}$")) and
  (has("hookSpecificOutput") | not)
' >/dev/null

printf '%s' "$stop_output" | jq -e '
  .continue == true and
  (.systemMessage | test("^✓ [0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}$"))
' >/dev/null

printf 'Codex plugin hooks passed.\n'
