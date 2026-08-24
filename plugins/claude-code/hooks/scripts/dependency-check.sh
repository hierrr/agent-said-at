#!/bin/bash
# SessionStart hook: the display hook needs jq. Without it, timestamps silently
# stay off (fail-safe), so surface that once per session instead of leaving the
# user wondering. Never blocks the session.
if command -v jq >/dev/null 2>&1; then
  exit 0
fi
printf '{"systemMessage": "agent-said-at: jq is not installed, so timestamps are disabled. Install it (macOS: brew install jq — built in on macOS 15+ / Linux: sudo apt-get install jq / Windows: winget install jqlang.jq) and restart Claude Code."}\n'
exit 0
