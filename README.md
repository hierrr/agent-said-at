# agent-said-at

> "What time did you say?"

Per-message timestamps for **Claude Code** and **Codex CLI** — small shell hooks, display-only, no services, nothing phoned home.

<p>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/platform-macOS%20%C2%B7%20Linux%20%C2%B7%20Windows(beta)-lightgrey.svg" alt="Platform">
</p>

<p>English · <a href="README.ko.md">한국어</a></p>

---

## What you get

**Claude Code** — your prompt's send time appears right below what you typed, and every assistant message starts with an inline stamp, including each separate block within a single turn:

```
❯ ship it
  UserPromptSubmit says: 19:36:29
[19:36:32] Here's the plan: ...
[19:37:10] Done — tests pass.
```

- Assistant stamps are display-only, via the `MessageDisplay` hook: the transcript and the model's context keep the original text.
- Headless runs are exempt: under `claude -p` and the Agent SDK the "display" *is* stdout, so stamping there would corrupt the caller's data. The hook detects that (`CLAUDE_CODE_ENTRYPOINT=sdk-*`) and stays out of the way — piped output is byte-for-byte what Claude wrote, in both `--output-format text` and `.result` of `--output-format json`.
- `UserPromptSubmit says: ` is Claude Code's own label for hook messages — hardcoded in its renderer and not overridable from a hook, so the stamp itself stays bare (no icon, no arrow) to keep that line short.
- The send time also goes to the model as context (`Message sent at 19:36:29 KST`), so asking *"what time did I send that?"* just works.
- A session-start check warns once if `jq` is missing; otherwise it stays silent.

**Codex CLI** — Codex has no display-rewrite hook, so stamps attach as system messages below the conversation flow instead of inline:

```
↑ 19:49:46   ← when you sent your prompt
✓ 19:52:03   ← when the turn finished
```

- `UserPromptSubmit` shows the send time. Unlike Claude Code, Codex also renders a hook's model-facing context on screen, so handing it the time there would print the same stamp twice — the Codex side stays display-only.
- `Stop` shows when the turn completed.

## Install

The intended way: **hand the address to the agent itself** and let it do the work.

### Claude Code

Paste into a Claude Code session:

```
Install the agent-said-at plugin from https://github.com/hierrr/agent-said-at
```

Claude runs the plugin commands for you. To do it by hand instead:

```
/plugin marketplace add hierrr/agent-said-at
/plugin install agent-said-at@agent-said-at
```

Start a new session (or `/clear`) — stamps appear from the next assistant message.

### Codex

Paste into a Codex session:

```
Install the agent-said-at plugin from https://github.com/hierrr/agent-said-at
```

To do it by hand instead:

```sh
codex plugin marketplace add hierrr/agent-said-at
codex plugin add agent-said-at@agent-said-at
```

Start a new conversation, open `/hooks`, and trust the two plugin-bundled hooks. No files are copied into `~/.codex/hooks/`.

## Requirements

- **Claude Code display hook:** `jq` — preinstalled on macOS 15+; elsewhere `sudo apt-get install jq` (Linux) or `winget install jqlang.jq` (Windows). If it's missing, agent-said-at tells you once at session start and otherwise stays off without breaking anything.
- **Codex hooks:** plain POSIX `sh` — no dependencies.

## Windows (beta)

All hooks here are Bourne-shell scripts. On native Windows, Claude Code runs command hooks through PowerShell unless Git Bash is installed; with Git Bash present this should work, but it is untested. Treat native Windows as beta — WSL is the supported path.

## Uninstall

- **Claude Code:** `/plugin uninstall agent-said-at@agent-said-at`
- **Codex:** `codex plugin remove agent-said-at@agent-said-at`

## License

[MIT](LICENSE)
