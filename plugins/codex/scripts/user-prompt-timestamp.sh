#!/bin/sh
# Codex UserPromptSubmit hook — display-only.
#
# Shows the prompt send time in the UI without adding it to Codex's model
# context. The event JSON arrives on stdin; its contents are not needed. Fail
# safe if the system clock cannot be read.
cat >/dev/null || exit 0
clock=$(date '+%Y-%m-%d %H:%M:%S') || exit 0
printf '{"continue":true,"systemMessage":"↑ %s"}\n' "$clock"
