#!/bin/bash
# MessageDisplay hook — display-only.
#
# Prefixes the first rendered batch (index == 0) of each assistant message with
# an inline `[YYYY-MM-DD HH:MM:SS]` stamp, so every message a turn produces gets
# its own time. Later batches produce no output, which tells Claude Code to
# render the original text. The transcript and what the model sees keep it too.
#
# Headless guard: under `claude -p` (and the Agent SDK) "display" *is* stdout,
# so the stamp would land inside the caller's data — it shows up in
# --output-format text and in .result of --output-format json alike, which
# silently corrupts any pipeline that parses Claude's answer.
#
# Blacklist `sdk-*` rather than whitelisting `cli`: the desktop app and the IDE
# extensions report their own entrypoint values, and a whitelist would make
# stamps quietly vanish there. CLAUDE_CODE_ENTRYPOINT is set by Claude Code
# itself and is not inherited from the parent environment.
case "${CLAUDE_CODE_ENTRYPOINT:-}" in sdk-*) exit 0 ;; esac

# Fail safe: without jq, emit nothing so messages render unchanged.
command -v jq >/dev/null 2>&1 || exit 0
jq --arg ts "$(date '+%Y-%m-%d %H:%M:%S')" \
  'if .index == 0 then {hookSpecificOutput: {hookEventName: "MessageDisplay", displayContent: ("`[" + $ts + "]` " + .delta)}} else empty end'
