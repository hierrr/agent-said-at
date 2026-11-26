#!/bin/bash
# UserPromptSubmit hook — two jobs from a single `date` call.
#
#   systemMessage    — shows the send time on screen, right under your prompt.
#                      Claude Code prefixes every hook message with
#                      "<hookEvent> says: " (hardcoded in its renderer, not
#                      overridable from a hook), so the stamp itself stays
#                      bare — no icon, no arrow — to keep that line short.
#   additionalContext — hands the model the same time, so "what time did I
#                      ask that?" is answerable.
#
# Uses only printf and date; no jq, no dependencies.
stamp=$(date '+%Y-%m-%d %H:%M:%S %Z')
printf '{"systemMessage": "%s", "hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": "Message sent at %s"}}' "${stamp% *}" "$stamp"
