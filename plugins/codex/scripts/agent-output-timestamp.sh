#!/bin/sh
# Codex Stop hook — user-facing.
#
# Shows the local completion time after the final assistant output. The event
# JSON arrives on stdin; its contents are not needed. Fail safe if the system
# clock cannot be read.
cat >/dev/null || exit 0
stamp=$(date '+%Y-%m-%d %H:%M:%S') || exit 0
printf '{"continue":true,"systemMessage":"✓ %s"}\n' "$stamp"
